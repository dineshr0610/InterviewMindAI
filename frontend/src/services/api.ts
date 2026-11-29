import axios from 'axios'

const API_BASE_URL =
  (import.meta as any).env.VITE_API_URL || 'http://localhost:8000'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  // Local LLM turns (evaluation + next question) can take minutes on a 4 GB GPU.
  timeout: 360000,
})

// Debug request
api.interceptors.request.use(
  (config) => {
    console.log(
      '[API] Request:',
      config.method?.toUpperCase(),
      config.url
    )
    return config
  },
  (error) => {
    console.error('[API] Request error:', error)
    return Promise.reject(error)
  }
)

// Debug response
api.interceptors.response.use(
  (response) => {
    console.log(
      '[API] Response:',
      response.status,
      response.config.url
    )
    return response
  },
  (error) => {
    // Surface the server's own explanation (e.g. DATASET_UNAVAILABLE, validation errors)
    // instead of axios's generic "Request failed with status code ...".
    const data = error.response?.data
    const serverMessage =
      (data && (data.message || (typeof data.detail === 'string' ? data.detail : undefined))) || undefined
    if (serverMessage) {
      error.message = data?.error_code ? `${serverMessage} (${data.error_code})` : serverMessage
    } else if (!error.response) {
      // No HTTP response at all: the backend is not running or not reachable.
      error.message = `Cannot reach the backend at ${API_BASE_URL}. Check that it is running (run.bat starts it).`
    }
    console.error('[API] Response error:', error.response?.status, error.message)
    return Promise.reject(error)
  }
)

export default api
