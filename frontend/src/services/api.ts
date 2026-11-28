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
    console.error(
      '[API] Response error:',
      error.response?.status,
      error.message
    )
    return Promise.reject(error)
  }
)

export default api
