import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';

const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor (if auth tokens needed)
apiClient.interceptors.request.use(async (config) => {
  // Could add auth token here
  // const token = await AsyncStorage.getItem('auth_token');
  // if (token) {
  //   config.headers.Authorization = `Bearer ${token}`;
  // }
  return config;
});

export interface Lead {
  id: number;
  is_lead: boolean;
  confidence: number;
  intent_type: string;
  requested_items: string[];
  location: string | null;
  timeframe: string | null;
  budget_signal: string | null;
  urgency: 'low' | 'medium' | 'high';
  contact_method_hint: string;
  summary: string;
  score: number;
  status: 'new' | 'viewed' | 'responded' | 'archived';
  created_at: string;
  updated_at: string | null;
  email_message: {
    id: number;
    sender: string;
    subject: string;
    body: string;
    received_at: string;
  } | null;
}

export interface LeadListResponse {
  leads: Lead[];
  total: number;
  page: number;
  page_size: number;
}

export interface ResponseCreate {
  response_text: string;
  business_signature?: string;
}

export interface ResponseResult {
  success: boolean;
  response_id?: number;
  formatted_text?: string;
  message: string;
}

export interface FeedbackCreate {
  is_correct_classification: boolean;
  notes?: string;
}

export const api = {
  // Get leads list
  getLeads: async (params?: {
    page?: number;
    page_size?: number;
    status?: string;
    urgency?: string;
    min_score?: number;
    max_score?: number;
    is_lead?: boolean;
  }): Promise<LeadListResponse> => {
    const response = await apiClient.get('/api/leads', { params });
    return response.data;
  },

  // Get lead details
  getLead: async (leadId: number): Promise<Lead> => {
    const response = await apiClient.get(`/api/leads/${leadId}`);
    return response.data;
  },

  // Update lead status
  updateLeadStatus: async (leadId: number, status: string): Promise<Lead> => {
    const response = await apiClient.patch(`/api/leads/${leadId}/status`, null, {
      params: { status },
    });
    return response.data;
  },

  // Respond to lead
  respondToLead: async (
    leadId: number,
    responseData: ResponseCreate
  ): Promise<ResponseResult> => {
    const response = await apiClient.post(
      `/api/leads/${leadId}/respond`,
      responseData
    );
    return response.data;
  },

  // Submit feedback
  submitFeedback: async (
    leadId: number,
    feedbackData: FeedbackCreate
  ): Promise<any> => {
    const response = await apiClient.post(
      `/api/leads/${leadId}/feedback`,
      feedbackData
    );
    return response.data;
  },
};

export default api;

