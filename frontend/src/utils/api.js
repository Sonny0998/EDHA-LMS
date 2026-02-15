import axios from 'axios';

const API_URL = process.env.REACT_APP_BACKEND_URL + '/api';

const getAuthHeader = () => {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

export const coursesApi = {
  list: (publishedOnly = false) => 
    axios.get(`${API_URL}/courses?published_only=${publishedOnly}`, { headers: getAuthHeader() }),
  
  get: (id) => 
    axios.get(`${API_URL}/courses/${id}`, { headers: getAuthHeader() }),
  
  create: (data) => 
    axios.post(`${API_URL}/courses`, data, { headers: getAuthHeader() }),
  
  update: (id, data) => 
    axios.put(`${API_URL}/courses/${id}`, data, { headers: getAuthHeader() }),
  
  delete: (id) => 
    axios.delete(`${API_URL}/courses/${id}`, { headers: getAuthHeader() }),
  
  getStudents: (id) => 
    axios.get(`${API_URL}/courses/${id}/students`, { headers: getAuthHeader() }),
  
  getMyProgress: (id) => 
    axios.get(`${API_URL}/courses/${id}/my-progress`, { headers: getAuthHeader() }),
};

export const modulesApi = {
  list: (courseId) => 
    axios.get(`${API_URL}/courses/${courseId}/modules`, { headers: getAuthHeader() }),
  
  create: (courseId, data) => 
    axios.post(`${API_URL}/courses/${courseId}/modules`, data, { headers: getAuthHeader() }),
  
  update: (id, data) => 
    axios.put(`${API_URL}/modules/${id}`, data, { headers: getAuthHeader() }),
  
  delete: (id) => 
    axios.delete(`${API_URL}/modules/${id}`, { headers: getAuthHeader() }),
};

export const lessonsApi = {
  list: (moduleId) => 
    axios.get(`${API_URL}/modules/${moduleId}/lessons`, { headers: getAuthHeader() }),
  
  get: (id) => 
    axios.get(`${API_URL}/lessons/${id}`, { headers: getAuthHeader() }),
  
  create: (moduleId, data) => 
    axios.post(`${API_URL}/modules/${moduleId}/lessons`, data, { headers: getAuthHeader() }),
  
  update: (id, data) => 
    axios.put(`${API_URL}/lessons/${id}`, data, { headers: getAuthHeader() }),
  
  delete: (id) => 
    axios.delete(`${API_URL}/lessons/${id}`, { headers: getAuthHeader() }),
};

export const quizzesApi = {
  get: (id) => 
    axios.get(`${API_URL}/quizzes/${id}`, { headers: getAuthHeader() }),
  
  create: (courseId, data) => 
    axios.post(`${API_URL}/courses/${courseId}/quizzes`, data, { headers: getAuthHeader() }),
  
  getQuestions: (id) => 
    axios.get(`${API_URL}/quizzes/${id}/questions`, { headers: getAuthHeader() }),
  
  submit: (id, answers) => 
    axios.post(`${API_URL}/quizzes/${id}/submit`, { quiz_id: id, answers }, { headers: getAuthHeader() }),
  
  getAttempts: (id) => 
    axios.get(`${API_URL}/quizzes/${id}/attempts`, { headers: getAuthHeader() }),
};

export const enrollmentsApi = {
  enroll: (courseId, studentId) => 
    axios.post(`${API_URL}/enrollments`, { course_id: courseId, student_id: studentId }, { headers: getAuthHeader() }),
  
  getMyCourses: () => 
    axios.get(`${API_URL}/enrollments/my-courses`, { headers: getAuthHeader() }),
};

export const progressApi = {
  update: (lessonId, completed) => 
    axios.post(`${API_URL}/progress`, { lesson_id: lessonId, completed }, { headers: getAuthHeader() }),
};

export const forumsApi = {
  list: (courseId) => 
    axios.get(`${API_URL}/courses/${courseId}/forums`, { headers: getAuthHeader() }),
  
  create: (data) => 
    axios.post(`${API_URL}/forums`, data, { headers: getAuthHeader() }),
  
  getPosts: (forumId) => 
    axios.get(`${API_URL}/forums/${forumId}/posts`, { headers: getAuthHeader() }),
  
  createPost: (forumId, content, parentPostId = null) => 
    axios.post(`${API_URL}/forums/${forumId}/posts`, { content, parent_post_id: parentPostId }, { headers: getAuthHeader() }),
};

export const certificatesApi = {
  generate: (courseId) => 
    axios.post(`${API_URL}/courses/${courseId}/generate-certificate`, {}, { headers: getAuthHeader() }),
  
  getMyCertificates: () => 
    axios.get(`${API_URL}/my-certificates`, { headers: getAuthHeader() }),
};

export const usersApi = {
  list: (tenantId = null, role = null) => {
    const params = new URLSearchParams();
    if (tenantId) params.append('tenant_id', tenantId);
    if (role) params.append('role', role);
    return axios.get(`${API_URL}/users?${params.toString()}`, { headers: getAuthHeader() });
  },
  
  create: (data) => 
    axios.post(`${API_URL}/users`, data, { headers: getAuthHeader() }),
};

export const subscriptionsApi = {
  getMine: () => 
    axios.get(`${API_URL}/subscriptions/my-subscription`, { headers: getAuthHeader() }),
};

export const paymentsApi = {
  createCheckout: (packageId, originUrl) => 
    axios.post(`${API_URL}/payments/create-checkout?package_id=${packageId}&origin_url=${originUrl}`, {}, { headers: getAuthHeader() }),
  
  getCheckoutStatus: (sessionId) => 
    axios.get(`${API_URL}/payments/checkout-status/${sessionId}`, { headers: getAuthHeader() }),
};

export const aiApi = {
  generateContent: (prompt, contextType, additionalContext = null) => 
    axios.post(`${API_URL}/ai/generate-content`, {
      prompt,
      context_type: contextType,
      additional_context: additionalContext
    }, { headers: getAuthHeader() }),
};

export const uploadApi = {
  upload: (file) => {
    const formData = new FormData();
    formData.append('file', file);
    return axios.post(`${API_URL}/upload`, formData, {
      headers: {
        ...getAuthHeader(),
        'Content-Type': 'multipart/form-data'
      }
    });
  }
};
