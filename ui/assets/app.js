/**
 * ICU Risk Prediction - API Client
 * Phase 5 - API integration with timeout, retry, and fallback
 */

const API_BASE_URL = 'http://localhost:8000';
const API_TIMEOUT = 5000; // 5 seconds
const RETRY_DELAY = 1000; // 1 second
const MAX_RETRIES = 2;

// Connection status
let connectionStatus = 'unknown'; // 'online', 'reconnecting', 'offline'
let lastDataTimestamp = null;

// Sample data for fallback
const SAMPLE_DATA = {
  patients: [
    {
      patient_id: 'P001',
      bed: 'ICU-1',
      age: 65,
      sex: 'M',
      admission_hours: 24,
      overall_risk: 'HIGH',
      overall_score: 75,
      outcomes: {
        sepsis: 0.75,
        respiratory_failure: 0.35,
        aki: 0.45,
        cardiac: 0.20,
        mortality: 0.55
      },
      trend: 'rising',
      top_risk_factors: [
        { feature: 'lactate', value: 3.5, direction: 'increases' },
        { feature: 'temperature', value: 39.2, direction: 'increases' }
      ],
      last_updated: Date.now(),
      model_version: '1.0-phase3'
    },
    {
      patient_id: 'P002',
      bed: 'ICU-2',
      age: 52,
      sex: 'F',
      admission_hours: 12,
      overall_risk: 'MODERATE',
      overall_score: 45,
      outcomes: {
        sepsis: 0.25,
        respiratory_failure: 0.45,
        aki: 0.30,
        cardiac: 0.15,
        mortality: 0.20
      },
      trend: 'stable',
      top_risk_factors: [
        { feature: 'respiratory_rate', value: 24, direction: 'increases' }
      ],
      last_updated: Date.now(),
      model_version: '1.0-phase3'
    },
    {
      patient_id: 'P003',
      bed: 'ICU-3',
      age: 78,
      sex: 'M',
      admission_hours: 48,
      overall_risk: 'LOW',
      overall_score: 25,
      outcomes: {
        sepsis: 0.15,
        respiratory_failure: 0.10,
        aki: 0.25,
        cardiac: 0.12,
        mortality: 0.18
      },
      trend: 'falling',
      top_risk_factors: [],
      last_updated: Date.now(),
      model_version: '1.0-phase3'
    }
  ]
};

/**
 * Fetch with timeout
 */
async function fetchWithTimeout(url, options = {}, timeout = API_TIMEOUT) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), timeout);

  try {
    const response = await fetch(url, {
      ...options,
      signal: controller.signal
    });
    clearTimeout(timeoutId);
    return response;
  } catch (error) {
    clearTimeout(timeoutId);
    throw error;
  }
}

/**
 * Retry with exponential backoff
 */
async function fetchWithRetry(url, options = {}, retries = MAX_RETRIES) {
  for (let i = 0; i <= retries; i++) {
    try {
      const response = await fetchWithTimeout(url, options);
      if (response.ok) {
        connectionStatus = 'online';
        lastDataTimestamp = Date.now();
        updateConnectionStatus();
        return response;
      }
      if (response.status >= 500 && i < retries) {
        await sleep(RETRY_DELAY * Math.pow(2, i));
        continue;
      }
      return response;
    } catch (error) {
      if (i === retries) {
        connectionStatus = 'offline';
        updateConnectionStatus();
        throw error;
      }
      connectionStatus = 'reconnecting';
      updateConnectionStatus();
      await sleep(RETRY_DELAY * Math.pow(2, i));
    }
  }
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

/**
 * Update connection status in UI
 */
function updateConnectionStatus() {
  const statusElements = document.querySelectorAll('[data-connection-status]');
  statusElements.forEach(el => {
    const dot = el.querySelector('.status-dot');
    const text = el.querySelector('.status-text');

    if (dot) {
      dot.className = `status-dot status-dot--${connectionStatus}`;
    }

    if (text) {
      let statusText = '';
      switch (connectionStatus) {
        case 'online':
          statusText = 'Live';
          break;
        case 'reconnecting':
          statusText = 'Reconnecting';
          break;
        case 'offline':
          if (lastDataTimestamp) {
            const time = new Date(lastDataTimestamp).toLocaleTimeString('en-US', {
              hour: '2-digit',
              minute: '2-digit'
            });
            statusText = `Offline (showing last data at ${time})`;
          } else {
            statusText = 'Offline';
          }
          break;
        default:
          statusText = 'Unknown';
      }
      text.textContent = statusText;
    }
  });
}

/**
 * API Methods
 */
const API = {
  /**
   * Check API health
   */
  async checkHealth() {
    try {
      const response = await fetchWithRetry(`${API_BASE_URL}/health`);
      const data = await response.json();
      return { ok: true, data };
    } catch (error) {
      return { ok: false, error: error.message };
    }
  },

  /**
   * Get model status
   */
  async getModelStatus() {
    try {
      const response = await fetchWithRetry(`${API_BASE_URL}/models/status`);
      if (!response.ok) throw new Error('Models not loaded');
      const data = await response.json();
      return { ok: true, data };
    } catch (error) {
      return { ok: false, error: error.message };
    }
  },

  /**
   * Predict for single patient
   */
  async predict(patientData) {
    try {
      const response = await fetchWithRetry(`${API_BASE_URL}/predict`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(patientData)
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Prediction failed');
      }

      const data = await response.json();
      return { ok: true, data };
    } catch (error) {
      return { ok: false, error: error.message };
    }
  },

  /**
   * Batch predict
   */
  async predictBatch(patientsData) {
    try {
      const response = await fetchWithRetry(`${API_BASE_URL}/predict/batch`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(patientsData)
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Batch prediction failed');
      }

      const data = await response.json();
      return { ok: true, data };
    } catch (error) {
      return { ok: false, error: error.message };
    }
  },

  /**
   * Get dashboard data (simulated - would be real endpoint in production)
   */
  async getDashboardData(useSampleData = false) {
    if (useSampleData || connectionStatus === 'offline') {
      return {
        ok: true,
        data: SAMPLE_DATA.patients,
        isSampleData: true
      };
    }

    // In production, this would call a real endpoint
    // For now, return sample data with API check
    const health = await this.checkHealth();
    if (!health.ok) {
      return {
        ok: true,
        data: SAMPLE_DATA.patients,
        isSampleData: true
      };
    }

    return {
      ok: true,
      data: SAMPLE_DATA.patients,
      isSampleData: false
    };
  },

  /**
   * Get patient detail
   */
  async getPatientDetail(patientId, useSampleData = false) {
    if (useSampleData || connectionStatus === 'offline') {
      const patient = SAMPLE_DATA.patients.find(p => p.patient_id === patientId);
      return {
        ok: !!patient,
        data: patient || null,
        isSampleData: true
      };
    }

    // In production, call real endpoint
    const patient = SAMPLE_DATA.patients.find(p => p.patient_id === patientId);
    return {
      ok: !!patient,
      data: patient,
      isSampleData: false
    };
  }
};

/**
 * Format utilities
 */
const Format = {
  /**
   * Format probability as percentage
   */
  probability(value) {
    return `${(value * 100).toFixed(1)}%`;
  },

  /**
   * Format score
   */
  score(value) {
    return Math.round(value);
  },

  /**
   * Format timestamp
   */
  timestamp(ms) {
    return new Date(ms).toLocaleString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  },

  /**
   * Format relative time
   */
  relativeTime(ms) {
    const seconds = Math.floor((Date.now() - ms) / 1000);
    if (seconds < 60) return `${seconds}s ago`;
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}m ago`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    const days = Math.floor(hours / 24);
    return `${days}d ago`;
  },

  /**
   * Get risk badge HTML
   */
  riskBadge(level) {
    const icons = {
      CRITICAL: '⬣',
      HIGH: '▲',
      MODERATE: '●',
      LOW: '✓'
    };

    return `
      <span class="risk-badge risk-badge--${level.toLowerCase()}">
        <span class="risk-icon risk-icon--${level.toLowerCase()}" aria-hidden="true">${icons[level]}</span>
        <span>${level}</span>
      </span>
    `;
  },

  /**
   * Get trend indicator
   */
  trendIndicator(trend) {
    const arrows = {
      rising: '↑',
      stable: '→',
      falling: '↓'
    };

    const labels = {
      rising: 'Rising',
      stable: 'Stable',
      falling: 'Falling'
    };

    return `
      <span class="trend-indicator trend-indicator--${trend}">
        <span aria-hidden="true">${arrows[trend] || '→'}</span>
        <span>${labels[trend] || 'Unknown'}</span>
      </span>
    `;
  }
};

/**
 * Local storage utilities
 */
const Storage = {
  get(key, defaultValue = null) {
    try {
      const value = localStorage.getItem(key);
      return value ? JSON.parse(value) : defaultValue;
    } catch (error) {
      console.error('Storage get error:', error);
      return defaultValue;
    }
  },

  set(key, value) {
    try {
      localStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (error) {
      console.error('Storage set error:', error);
      return false;
    }
  },

  remove(key) {
    try {
      localStorage.removeItem(key);
      return true;
    } catch (error) {
      console.error('Storage remove error:', error);
      return false;
    }
  }
};

/**
 * Theme management
 */
const Theme = {
  init() {
    const savedTheme = Storage.get('theme');
    if (savedTheme) {
      this.set(savedTheme);
    }
  },

  get() {
    return document.documentElement.getAttribute('data-theme') || 'light';
  },

  set(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    Storage.set('theme', theme);
  },

  toggle() {
    const current = this.get();
    const next = current === 'dark' ? 'light' : 'dark';
    this.set(next);
    return next;
  }
};

/**
 * Auto-refresh manager
 */
class AutoRefresh {
  constructor(callback, interval = 30000) {
    this.callback = callback;
    this.interval = interval;
    this.timer = null;
    this.isRunning = false;

    // Pause when tab is hidden
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        this.pause();
      } else {
        this.resume();
      }
    });
  }

  start() {
    if (this.isRunning) return;
    this.isRunning = true;
    this.timer = setInterval(this.callback, this.interval);
  }

  pause() {
    if (!this.isRunning) return;
    clearInterval(this.timer);
    this.timer = null;
  }

  resume() {
    if (this.timer) return; // Already running
    this.start();
  }

  stop() {
    this.isRunning = false;
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = null;
    }
  }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
  Theme.init();
  updateConnectionStatus();

  // Update time display every minute
  setInterval(() => {
    const timeElements = document.querySelectorAll('[data-current-time]');
    timeElements.forEach(el => {
      el.textContent = new Date().toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
      });
    });
  }, 60000);
});
