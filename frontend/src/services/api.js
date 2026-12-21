/**
 * API Service Module
 * 
 * Handles all HTTP communication with the backend API
 * Includes error handling, request/response interceptors,
 * and environment-based configuration
 */

import axios from 'axios';

// ============================================================================
// CONFIGURATION
// ============================================================================

const API_HOST =
  typeof window === 'undefined' ? '127.0.0.1' : window.location.hostname;
const configuredApiUrl = (process.env.REACT_APP_API_URL || '').trim();
export const getApiConfigurationError = (apiUrl, frontendOrigin) => {
  if (!apiUrl) {
    return 'Set REACT_APP_API_URL to the deployed Django backend URL in Vercel.';
  }

  let parsedApiUrl;
  try {
    parsedApiUrl = new URL(apiUrl);
  } catch {
    return 'REACT_APP_API_URL must be an absolute Django backend URL.';
  }
  if (parsedApiUrl.protocol !== 'https:') {
    return 'REACT_APP_API_URL must use HTTPS in production.';
  }
  const hasDuplicateScheme = ['http', 'https'].includes(parsedApiUrl.hostname);
  const pointsToFrontend = frontendOrigin && parsedApiUrl.origin === frontendOrigin;
  if (hasDuplicateScheme || pointsToFrontend) {
    return 'REACT_APP_API_URL must point to the Django backend, not this frontend URL.';
  }
  return '';
};
const apiConfigurationError =
  process.env.NODE_ENV === 'production'
    ? getApiConfigurationError(
        configuredApiUrl,
        typeof window === 'undefined' ? '' : window.location.origin
      )
    : '';
export const API_URL = configuredApiUrl
  ? `${configuredApiUrl.replace(/\/+$/, '')}/`
  : `http://${API_HOST}:8000/api/`;
const LOG_LEVEL = process.env.REACT_APP_LOG_LEVEL || 'info';

// ============================================================================
// LOGGER UTILITY
// ============================================================================

const logger = {
  log: (message, data = null) => {
    if (['debug', 'info'].includes(LOG_LEVEL)) {
      console.log(`[API] ${message}`, data);
    }
  },
  warn: (message, data = null) => {
    console.warn(`[API WARNING] ${message}`, data);
  },
  error: (message, error = null) => {
    console.error(`[API ERROR] ${message}`, error);
  }
};

// ============================================================================
// AXIOS INSTANCE
// ============================================================================

const API = axios.create({
  baseURL: API_URL,
  timeout: 30000, // 30 second timeout
  headers: {
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest',
  },
  withCredentials: true // Enable cookies
});

// Utility: read cookie value by name (simple parser)
const getCookie = (name) => {
  if (typeof document === 'undefined') return null;
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(';').shift();
  return null;
};

// ============================================================================
// REQUEST INTERCEPTOR
// ============================================================================

API.interceptors.request.use(
  (config) => {
    if (apiConfigurationError) {
      return Promise.reject(new Error(apiConfigurationError));
    }
    logger.log('API Request:', { method: config.method, url: config.url });
    
    // Add auth token if available
    const authToken = localStorage.getItem('auth_token');
    if (authToken) {
      config.headers['Authorization'] = `Bearer ${authToken}`;
    }
    
    // Add CSRF token for unsafe methods when using SessionAuthentication
    const method = (config.method || '').toLowerCase();
    if (['post', 'put', 'patch', 'delete'].includes(method)) {
      const csrf = getCookie('csrftoken') || getCookie('csrfmiddlewaretoken');
      if (csrf) {
        config.headers['X-CSRFToken'] = csrf;
      }
    }
    
    // Handle FormData - don't set Content-Type, let browser set it with boundary
    if (config.data instanceof FormData) {
      // Remove Content-Type header to let browser set it with correct boundary
      delete config.headers['Content-Type'];
    }
    
    // Add request timestamp for tracking
    config.metadata = { startTime: new Date() };
    
    return config;
  },
  (error) => {
    logger.error('Request interceptor error:', error);
    return Promise.reject(error);
  }
);

// ============================================================================
// RESPONSE INTERCEPTOR
// ============================================================================

API.interceptors.response.use(
  (response) => {
    // Log response time
    const duration = new Date() - response.config.metadata.startTime;
    logger.log(`API Response (${duration}ms):`, { 
      status: response.status, 
      url: response.config.url 
    });
    
    return response;
  },
  (error) => {
    // Handle response errors
    if (error.response) {
      const { status, data } = error.response;
      
      // Handle specific status codes
      switch (status) {
        case 401:
          if (!error.config?.url?.endsWith('/login/')) {
            logger.warn('Unauthorized - clearing session');
            localStorage.removeItem('student');
            localStorage.removeItem('admin');
            localStorage.removeItem('auth_token');
            window.location.href = '/';
          }
          break;
          
        case 403:
          logger.warn('Forbidden - insufficient permissions');
          break;
          
        case 429:
          logger.warn('Rate limit exceeded');
          break;
          
        case 500:
          logger.error('Server error:', data);
          break;
          
        default:
          logger.error(`HTTP ${status}:`, data);
      }
    } else if (error.request) {
      logger.error('No response received:', error.request);
    } else {
      logger.error('Request error:', error.message);
    }
    
    return Promise.reject(error);
  }
);

// ============================================================================
// API CALL WRAPPER WITH ERROR HANDLING
// ============================================================================

const handleApiError = (error) => {
  let message = 'An error occurred';
  let details = null;
  
  if (error.response) {
    const { data } = error.response;
    
    // Extract message from response
    if (data.message) {
      message = data.message;
    } else if (data.error) {
      message = data.error;
    } else if (data.detail) {
      message = data.detail;
    } else if (Array.isArray(data)) {
      message = JSON.stringify(data);
    }
    
    details = data;
  } else if (error.message) {
    message = error.message;
  }
  
  return {
    success: false,
    message,
    details,
    statusCode: error.response?.status || 0,
  };
};

// ============================================================================
// STUDENT API ENDPOINTS
// ============================================================================

export const studentAPI = {
  sendVerificationCode: async (email) => {
    try {
      const response = await API.post('students/register/send-verification-code/', { email });
      return {
        success: true,
        message: response.data.message,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },

  register: async (formData) => {
    try {
      const response = await API.post('students/register/', formData);
      return {
        success: true,
        data: response.data,
        message: response.data.message,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },

  login: async (username, password) => {
    try {
      const response = await API.post('students/login/', { username, password });
      const student = response.data;
      
      // Store session
      localStorage.setItem('student', JSON.stringify(student));
      if (response.data.token) {
        localStorage.setItem('auth_token', response.data.token);
      }
      
      logger.log('Student login successful:', student.username);
      
      return {
        success: true,
        data: student,
        message: 'Login successful'
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  getProfile: async (studentId) => {
    try {
      const response = await API.get(`students/${studentId}/`);
      return {
        success: true,
        data: response.data,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
};

// ============================================================================
// ADMIN API ENDPOINTS
// ============================================================================

export const adminAPI = {
  sendVerificationCode: async (email) => {
    try {
      const response = await API.post('students/admin/register/send-verification-code/', { email });
      return {
        success: true,
        message: response.data.message,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },

  register: async (registrationData) => {
    try {
      const response = await API.post('students/admin/register/', registrationData);
      return {
        success: true,
        data: response.data,
        message: response.data.message,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },

  login: async (username, password) => {
    try {
      localStorage.removeItem('auth_token');
      const response = await API.post('students/admin/login/', { username, password });
      if (!response.data.access) {
        throw new Error('Admin login response did not include an access token.');
      }
      const admin = {
        id: response.data.id,
        username: response.data.username,
        email: response.data.email,
        is_staff: response.data.is_staff,
        is_superuser: response.data.is_superuser,
      };

      localStorage.setItem('admin', JSON.stringify(admin));
      localStorage.setItem('auth_token', response.data.access);

      logger.log('Admin login successful:', admin.username);

      return {
        success: true,
        data: admin,
        message: 'Login successful'
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  getAllStudents: async () => {
    try {
      const response = await API.get('students/admin/students/');
      return {
        success: true,
        data: response.data,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  addStudent: async (formData) => {
    try {
      const response = await API.post('students/admin/create-student/', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      logger.log('Student added successfully');
      return {
        success: true,
        data: response.data,
        message: 'Student added successfully'
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  deleteStudent: async (studentId) => {
    try {
      const response = await API.delete(`students/admin/delete/${studentId}/`);
      logger.log(`Student ${studentId} deleted`);
      return {
        success: true,
        data: response.data,
        message: 'Student deleted successfully'
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  getStatistics: async () => {
    try {
      const response = await API.get('students/admin/statistics/');
      return {
        success: true,
        data: response.data,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  getAttendanceDashboard: async () => {
    try {
      const response = await API.get('attendance/admin/dashboard/');
      return {
        success: true,
        data: response.data,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
};

// ============================================================================
// ATTENDANCE API ENDPOINTS
// ============================================================================

export const attendanceAPI = {
  markAttendance: async (studentId, imageBase64) => {
    try {
      const response = await API.post('attendance/mark/', {
        student_id: studentId,
        image: imageBase64,
      });
      logger.log('Attendance marked for student:', studentId);
      return {
        success: true,
        data: response.data,
        message: 'Attendance marked successfully'
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
  
  getAttendanceReport: async (studentId, startDate = null, endDate = null) => {
    try {
      let url = `attendance/report/${studentId}/`;
      if (startDate && endDate) {
        url += `?start_date=${startDate}&end_date=${endDate}`;
      }
      const response = await API.get(url);
      return {
        success: true,
        data: response.data,
      };
    } catch (error) {
      return handleApiError(error);
    }
  },
};

// ============================================================================
// UTILITY FUNCTIONS
// ============================================================================

/**
 * Check if user session is still valid
 * @returns {boolean} True if session is valid
 */
export const isSessionValid = () => {
  const student = localStorage.getItem('student');
  const admin = localStorage.getItem('admin');
  return !!(student || admin);
};

/**
 * Clear all session data
 */
export const clearSession = () => {
  logger.log('Clearing session');
  localStorage.removeItem('student');
  localStorage.removeItem('admin');
  localStorage.removeItem('auth_token');
};

/**
 * Get current user (student or admin)
 * @returns {Object|null} User object or null
 */
export const getCurrentUser = () => {
  const student = localStorage.getItem('student');
  const admin = localStorage.getItem('admin');
  
  if (student) return JSON.parse(student);
  if (admin) return JSON.parse(admin);
  return null;
};

/**
 * Set API base URL (useful for testing)
 * @param {string} url - New base URL
 */
export const setAPIBaseURL = (url) => {
  API.defaults.baseURL = url;
  logger.log('API base URL updated:', url);
};

export default API;

