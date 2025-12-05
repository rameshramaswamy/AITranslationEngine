import axios from "axios";

// In production, use environment variable: process.env.NEXT_PUBLIC_API_URL
const API_URL = "http://localhost:8000/api/v1";

export const apiClient = axios.create({
  baseURL: API_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Interceptor to inject Token
apiClient.interceptors.request.use((config) => {
  // In a real app, use NextAuth.js or Context
  // For prototype, we simulate a login by manually setting this in console
  // localStorage.setItem('token', 'your-jwt')
  const token =
    typeof window !== "undefined" ? localStorage.getItem("token") : null;

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export interface Job {
  id: string;
  file_name: string;
  status: "QUEUED" | "PROCESSING" | "COMPLETED" | "FAILED";
  progress_percent: number;
  created_at: string;
}
