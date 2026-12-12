import numpy as np
import xgboost as xgb
import tensorflow as tf
from tensorflow.keras.layers import Layer
from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import LSTM, Dense, Dropout, Masking, Bidirectional, Input
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from pathlib import Path
import joblib
import logging

logger = logging.getLogger('phase3')

class XGBoostEnsemble:
    """5 separate XGBoost classifiers, one per outcome."""
    def __init__(self, config: dict):
        self.config = config
        self.models = {}  # outcome_name -> XGBClassifier
        self.outcome_names = config['data']['outcome_names']
    
    def train(self, X_train_flat, y_train, X_val_flat, y_val):
        """Train 5 XGBoost models. X should be 2D (N, 1848)."""
        for i, name in enumerate(self.outcome_names):
            logger.info(f'Training XGBoost for {name}...')
            model = xgb.XGBClassifier(
                n_estimators=self.config['model']['xgboost']['n_estimators'],
                max_depth=self.config['model']['xgboost']['max_depth'],
                learning_rate=self.config['model']['xgboost']['learning_rate'],
                subsample=self.config['model']['xgboost']['subsample'],
                colsample_bytree=self.config['model']['xgboost']['colsample_bytree'],
                scale_pos_weight=self.config['model']['xgboost']['scale_pos_weight'],
                eval_metric='auc',
                random_state=42,
                n_jobs=self.config['model']['xgboost'].get('n_jobs', -1),
                use_label_encoder=False
            )
            model.fit(
                X_train_flat, y_train[:, i],
                eval_set=[(X_val_flat, y_val[:, i])],
                verbose=False
            )
            self.models[name] = model
            # Log AUC
            val_pred = model.predict_proba(X_val_flat)[:, 1]
            auc = roc_auc_score(y_val[:, i], val_pred)
            logger.info(f'  {name} val AUC: {auc:.4f}')
    
    def predict(self, X_flat):
        """Return (N, 5) probability predictions."""
        preds = np.zeros((X_flat.shape[0], len(self.outcome_names)))
        for i, name in enumerate(self.outcome_names):
            preds[:, i] = self.models[name].predict_proba(X_flat)[:, 1]
        return preds
    
    def save(self, model_dir):
        """Save each model as pickle."""
        Path(model_dir).mkdir(parents=True, exist_ok=True)
        for name, model in self.models.items():
            joblib.dump(model, Path(model_dir) / f'xgb_{name}.pkl')
    
    def load(self, model_dir):
        for name in self.outcome_names:
            self.models[name] = joblib.load(Path(model_dir) / f'xgb_{name}.pkl')
    
    def get_feature_importance(self):
        """Return dict of feature importances per outcome."""
        return {name: model.feature_importances_ for name, model in self.models.items()}


class AttentionLayer(Layer):
    """Bahdanau-style attention for temporal sequences."""
    def __init__(self, attention_dim=32, **kwargs):
        super().__init__(**kwargs)
        self.attention_dim = attention_dim
    
    def build(self, input_shape):
        # input_shape: (batch, timesteps, features)
        self.W = self.add_weight(name='attention_W', 
                                 shape=(input_shape[-1], self.attention_dim),
                                 initializer='glorot_uniform', trainable=True)
        self.b = self.add_weight(name='attention_b',
                                 shape=(self.attention_dim,),
                                 initializer='zeros', trainable=True)
        self.u = self.add_weight(name='attention_u',
                                 shape=(self.attention_dim, 1),
                                 initializer='glorot_uniform', trainable=True)
        super().build(input_shape)
    
    def call(self, x):
        # x: (batch, timesteps, features)
        # Compute attention scores
        uit = tf.tanh(tf.tensordot(x, self.W, axes=1) + self.b)  # (batch, T, att_dim)
        ait = tf.tensordot(uit, self.u, axes=1)  # (batch, T, 1)
        ait = tf.squeeze(ait, axis=-1)  # (batch, T)
        ait = tf.nn.softmax(ait, axis=1)  # (batch, T)
        
        # Weighted sum
        weighted = x * tf.expand_dims(ait, axis=-1)  # (batch, T, features)
        output = tf.reduce_sum(weighted, axis=1)  # (batch, features)
        
        self.attention_weights = ait  # Save for interpretability
        return output
    
    def get_config(self):
        config = super().get_config()
        config.update({'attention_dim': self.attention_dim})
        return config


class LSTMModel:
    """Bidirectional LSTM for multi-task ICU outcome prediction."""
    def __init__(self, config: dict):
        self.config = config
        self.model = None
        self.history = None
    
    def build(self, input_shape=(24, 77)):
        cfg = self.config['model']['lstm']
        model = Sequential([
            Masking(mask_value=0.0, input_shape=input_shape),
            Bidirectional(LSTM(cfg['units_1'], return_sequences=True)),
            Dropout(cfg['dropout_rate']),
            Bidirectional(LSTM(cfg['units_2'], return_sequences=False)),
            Dropout(cfg['dropout_rate']),
            Dense(cfg['dense_units'], activation=cfg['activation']),
            Dense(self.config['data']['n_outcomes'], activation=cfg['output_activation'])
        ])
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=self.config['training']['initial_lr']),
            loss='binary_crossentropy',
            metrics=[tf.keras.metrics.AUC(name='auc')]
        )
        self.model = model
        return model
    
    def train(self, X_train, y_train, X_val, y_val):
        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor='val_loss',
                patience=self.config['training']['early_stopping_patience'],
                min_delta=self.config['training']['early_stopping_min_delta'],
                restore_best_weights=True
            ),
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss',
                factor=self.config['training']['lr_schedule_factor'],
                patience=self.config['training']['lr_schedule_patience'],
                min_lr=1e-6
            )
        ]
        self.history = self.model.fit(
            X_train, y_train,
            validation_data=(X_val, y_val),
            epochs=self.config['training']['epochs'],
            batch_size=self.config['training']['batch_size'],
            callbacks=callbacks,
            verbose=1
        )
        return self.history
    
    def predict(self, X):
        return self.model.predict(X, verbose=0)
    
    def save(self, filepath):
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        self.model.save(filepath)
    
    def load(self, filepath):
        self.model = tf.keras.models.load_model(filepath)


class AttentionLSTMModel:
    """LSTM with Bahdanau attention for interpretable predictions."""
    def __init__(self, config: dict):
        self.config = config
        self.model = None
        self.history = None
    
    def build(self, input_shape=(24, 77)):
        cfg = self.config['model']['attention_lstm']
        
        inputs = Input(shape=input_shape)
        masked = Masking(mask_value=0.0)(inputs)
        lstm_out = LSTM(cfg['lstm_units'], return_sequences=True)(masked)
        lstm_out = Dropout(cfg['dropout_rate'])(lstm_out)
        
        # Apply attention
        attention_out = AttentionLayer(attention_dim=cfg['attention_dim'])(lstm_out)
        
        dense = Dense(cfg['dense_units'], activation='relu')(attention_out)
        dense = Dropout(cfg['dropout_rate'])(dense)
        outputs = Dense(self.config['data']['n_outcomes'], activation='sigmoid')(dense)
        
        model = Model(inputs=inputs, outputs=outputs)
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=self.config['training']['initial_lr']),
            loss='binary_crossentropy',
            metrics=[tf.keras.metrics.AUC(name='auc')]
        )
        self.model = model
        return model
    
    def train(self, X_train, y_train, X_val, y_val):
        callbacks = [
            tf.keras.callbacks.EarlyStopping(
                monitor='val_loss', patience=self.config['training']['early_stopping_patience'],
                min_delta=self.config['training']['early_stopping_min_delta'],
                restore_best_weights=True),
            tf.keras.callbacks.ReduceLROnPlateau(
                monitor='val_loss', factor=self.config['training']['lr_schedule_factor'],
                patience=self.config['training']['lr_schedule_patience'], min_lr=1e-6)
        ]
        self.history = self.model.fit(
            X_train, y_train, validation_data=(X_val, y_val),
            epochs=self.config['training']['epochs'],
            batch_size=self.config['training']['batch_size'],
            callbacks=callbacks, verbose=1)
        return self.history
    
    def predict(self, X):
        return self.model.predict(X, verbose=0)
    
    def save(self, filepath):
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        self.model.save(filepath)
    
    def load(self, filepath):
        self.model = tf.keras.models.load_model(filepath, custom_objects={'AttentionLayer': AttentionLayer})


class EnsembleMetaLearner:
    """Stacking ensemble using LogisticRegression as meta-learner."""
    def __init__(self, config: dict):
        self.config = config
        self.meta_models = {}  # outcome_name -> LogisticRegression
        self.outcome_names = config['data']['outcome_names']
        self.weights = {}  # Store learned weights
    
    def create_meta_features(self, xgb_preds, lstm_preds, attn_preds):
        """Stack predictions from 3 base models into (N, 15) meta-features."""
        return np.hstack([xgb_preds, lstm_preds, attn_preds])
    
    def train(self, X_meta, y):
        for i, name in enumerate(self.outcome_names):
            lr = LogisticRegression(max_iter=self.config['model']['ensemble']['max_iter'],
                                    random_state=42)
            # Use only the 3 predictions for this outcome (columns i, i+5, i+10)
            meta_cols = [i, i + 5, i + 10]  # xgb[i], lstm[i], attn[i]
            lr.fit(X_meta[:, meta_cols], y[:, i])
            self.meta_models[name] = lr
            self.weights[name] = {'xgb': lr.coef_[0][0], 'lstm': lr.coef_[0][1], 'attn': lr.coef_[0][2]}
            logger.info(f'  {name} weights: XGB={lr.coef_[0][0]:.3f}, LSTM={lr.coef_[0][1]:.3f}, Attn={lr.coef_[0][2]:.3f}')
    
    def predict(self, X_meta):
        preds = np.zeros((X_meta.shape[0], len(self.outcome_names)))
        for i, name in enumerate(self.outcome_names):
            meta_cols = [i, i + 5, i + 10]
            preds[:, i] = self.meta_models[name].predict_proba(X_meta[:, meta_cols])[:, 1]
        return preds
    
    def save(self, filepath):
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({'models': self.meta_models, 'weights': self.weights}, filepath)
    
    def load(self, filepath):
        data = joblib.load(filepath)
        self.meta_models = data['models']
        self.weights = data['weights']
