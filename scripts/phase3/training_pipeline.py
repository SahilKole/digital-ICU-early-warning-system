import logging
import numpy as np
from pathlib import Path
from .model_builders import XGBoostEnsemble, LSTMModel, AttentionLSTMModel, EnsembleMetaLearner

logger = logging.getLogger('phase3')

class Phase3Pipeline:
    def __init__(self, config):
        self.config = config
        self.xgb_model = None
        self.lstm_model = None
        self.attn_model = None
        self.ensemble = None
        self.predictions = {}  # model_name -> {val: (N,5), test: (N,5)}
    
    def train_all(self, data):
        X_train, y_train = data['X_train'], data['y_train']
        X_val, y_val = data['X_val'], data['y_val']
        X_test, y_test = data['X_test'], data['y_test']
        
        # Flatten for XGBoost
        X_train_flat = X_train.reshape(X_train.shape[0], -1)
        X_val_flat = X_val.reshape(X_val.shape[0], -1)
        X_test_flat = X_test.reshape(X_test.shape[0], -1)
        
        # 1. XGBoost
        logger.info('='*60)
        logger.info('TRAINING XGBOOST ENSEMBLE')
        logger.info('='*60)
        self.xgb_model = XGBoostEnsemble(self.config)
        self.xgb_model.train(X_train_flat, y_train, X_val_flat, y_val)
        self.predictions['XGBoost'] = {
            'val': self.xgb_model.predict(X_val_flat),
            'test': self.xgb_model.predict(X_test_flat)
        }
        self.xgb_model.save(Path(self.config['output']['model_dir']) / 'xgboost')
        
        # 2. LSTM
        logger.info('='*60)
        logger.info('TRAINING LSTM MODEL')
        logger.info('='*60)
        self.lstm_model = LSTMModel(self.config)
        self.lstm_model.build(input_shape=(X_train.shape[1], X_train.shape[2]))
        self.lstm_model.model.summary(print_fn=logger.info)
        self.lstm_model.train(X_train, y_train, X_val, y_val)
        self.predictions['LSTM'] = {
            'val': self.lstm_model.predict(X_val),
            'test': self.lstm_model.predict(X_test)
        }
        self.lstm_model.save(str(Path(self.config['output']['model_dir']) / 'lstm' / 'lstm_model.keras'))
        
        # 3. Attention-LSTM
        logger.info('='*60)
        logger.info('TRAINING ATTENTION-LSTM MODEL')
        logger.info('='*60)
        self.attn_model = AttentionLSTMModel(self.config)
        self.attn_model.build(input_shape=(X_train.shape[1], X_train.shape[2]))
        self.attn_model.model.summary(print_fn=logger.info)
        self.attn_model.train(X_train, y_train, X_val, y_val)
        self.predictions['Attention-LSTM'] = {
            'val': self.attn_model.predict(X_val),
            'test': self.attn_model.predict(X_test)
        }
        self.attn_model.save(str(Path(self.config['output']['model_dir']) / 'attention' / 'attention_lstm_model.keras'))
        
        # 4. Ensemble
        logger.info('='*60)
        logger.info('TRAINING ENSEMBLE META-LEARNER')
        logger.info('='*60)
        self.ensemble = EnsembleMetaLearner(self.config)
        X_meta_val = self.ensemble.create_meta_features(
            self.predictions['XGBoost']['val'],
            self.predictions['LSTM']['val'],
            self.predictions['Attention-LSTM']['val']
        )
        X_meta_test = self.ensemble.create_meta_features(
            self.predictions['XGBoost']['test'],
            self.predictions['LSTM']['test'],
            self.predictions['Attention-LSTM']['test']
        )
        self.ensemble.train(X_meta_val, y_val)
        self.predictions['Ensemble'] = {
            'val': self.ensemble.predict(X_meta_val),
            'test': self.ensemble.predict(X_meta_test)
        }
        self.ensemble.save(str(Path(self.config['output']['model_dir']) / 'ensemble' / 'meta_learners.pkl'))
        
        logger.info('='*60)
        logger.info('ALL MODELS TRAINED SUCCESSFULLY')
        logger.info('='*60)
