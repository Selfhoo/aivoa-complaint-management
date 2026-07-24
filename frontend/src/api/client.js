import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const api = axios.create({ baseURL });

// Small helper so thunks can surface the backend's `detail` message
// (FastAPI's HTTPException shape) instead of a generic Axios error.
export function apiErrorMessage(error) {
  return (
    error?.response?.data?.detail ||
    error?.message ||
    "Something went wrong talking to the server."
  );
}

export default api;
