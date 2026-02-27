import axios from 'axios';

const api = axios.create({
    baseURL: '/api',
    timeout: 30000,
    headers: { 'Content-Type': 'application/json' },
});

// ── Resources ────────────────────────────────────────────────
export const fetchResources = async (params = {}) => {
    const { data } = await api.get('/resources/', { params });
    return data;
};

export const fetchResource = async (id) => {
    const { data } = await api.get(`/resources/${id}`);
    return data;
};

export const createResource = async (payload) => {
    const { data } = await api.post('/resources/', payload);
    return data;
};

export const updateResource = async (id, payload) => {
    const { data } = await api.patch(`/resources/${id}`, payload);
    return data;
};

export const deleteResource = async (id) => {
    await api.delete(`/resources/${id}`);
};

// ── Search ───────────────────────────────────────────────────
export const searchResources = async (params) => {
    const { data } = await api.get('/search/', { params });
    return data;
};

// ── Agents ───────────────────────────────────────────────────
export const triggerScout = async (payload = {}) => {
    const { data } = await api.post('/agents/scout', payload);
    return data;
};

export const triggerAnalysis = async (payload = {}) => {
    const { data } = await api.post('/agents/analyze', payload);
    return data;
};

export const getTaskStatus = async (taskId) => {
    const { data } = await api.get(`/agents/status/${taskId}`);
    return data;
};

// ── Content ──────────────────────────────────────────────────
export const fetchContentIdeas = async (params = {}) => {
    const { data } = await api.get('/content/ideas', { params });
    return data;
};

export const generateContent = async (payload) => {
    const { data } = await api.post('/content/generate', payload);
    return data;
};

export const updateContentIdea = async (id, payload) => {
    const { data } = await api.patch(`/content/ideas/${id}`, payload);
    return data;
};

export default api;
