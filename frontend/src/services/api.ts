import axios from 'axios';
import {
  CropDiagnosisResponse,
  DiagnosisContextPayload,
  ScanFeedbackPayload,
  ScanFeedbackResponse,
  ScanListResponse,
  ChatRequest,
  ChatResponse,
  IrrigationRequest,
  IrrigationResponse,
  SystemHealth,
  AiHealth,
  UserProfile,
  AuthResponse,
  LoginPayload,
  RegisterPayload
} from '../types';

const getApiBase = (): string => {
  const envUrl = (import.meta as any).env?.VITE_API_BASE_URL;
  if (envUrl && typeof envUrl === 'string' && envUrl.trim() !== '') {
    return envUrl.trim();
  }
  return 'https://cropsathi-2vum.onrender.com/api';
};

const API_BASE = getApiBase();

const apiClient = axios.create({
  baseURL: API_BASE,
  timeout: 35000, // 35 seconds for image inference
  headers: {
    'Accept': 'application/json',
  }
});

// Automatic Bearer Token Interceptor
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('cropsathi_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const api = {
  // Authentication & Profile
  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const res = await apiClient.post<AuthResponse>('/auth/register', payload);
    return res.data;
  },

  async login(payload: LoginPayload): Promise<AuthResponse> {
    const res = await apiClient.post<AuthResponse>('/auth/login', payload);
    return res.data;
  },

  async getMe(): Promise<UserProfile> {
    const res = await apiClient.get<UserProfile>('/auth/me');
    return res.data;
  },

  // Knowledge Base & Expert Verification
  async getKnowledgeRecords(params?: {
    crop_name?: string;
    record_type?: string;
    review_status?: string;
    search?: string;
  }): Promise<{ total: number; items: any[] }> {
    const res = await apiClient.get<{ total: number; items: any[] }>('/knowledge/records', { params });
    return res.data;
  },

  async approveKnowledgeRecord(
    recordId: string,
    payload: { reference_source: string; expert_reviewer?: string }
  ): Promise<any> {
    const res = await apiClient.post(`/knowledge/records/${recordId}/approve`, payload);
    return res.data;
  },

  async updateKnowledgeRecord(recordId: string, payload: Record<string, any>): Promise<any> {
    const res = await apiClient.put(`/knowledge/records/${recordId}`, payload);
    return res.data;
  },

  // Farmer Ecosystem (Profile, Farms, Crops, Timeline, Consultations, Notifications)
  async getFarmerProfile(): Promise<UserProfile> {
    const res = await apiClient.get<UserProfile>('/farmer/profile');
    return res.data;
  },

  async updateFarmerProfile(payload: Record<string, any>): Promise<UserProfile> {
    const res = await apiClient.put<UserProfile>('/farmer/profile', payload);
    return res.data;
  },

  async getFarms(): Promise<{ total: number; items: any[] }> {
    const res = await apiClient.get('/farmer/farms');
    return res.data;
  },

  async createFarm(payload: Record<string, any>): Promise<any> {
    const res = await apiClient.post('/farmer/farms', payload);
    return res.data;
  },

  async getCropRecords(): Promise<{ total: number; items: any[] }> {
    const res = await apiClient.get('/farmer/crops');
    return res.data;
  },

  async createCropRecord(payload: Record<string, any>): Promise<any> {
    const res = await apiClient.post('/farmer/crops', payload);
    return res.data;
  },

  async getHealthTimeline(crop?: string): Promise<{ total: number; items: any[] }> {
    const res = await apiClient.get('/farmer/timeline', { params: crop ? { crop } : undefined });
    return res.data;
  },

  async getVerifiedExperts(): Promise<{ total: number; items: any[] }> {
    const res = await apiClient.get('/consultations/experts');
    return res.data;
  },

  async getConsultations(): Promise<{ total: number; items: any[] }> {
    const res = await apiClient.get('/consultations');
    return res.data;
  },

  async createConsultation(payload: Record<string, any>): Promise<any> {
    const res = await apiClient.post('/consultations', payload);
    return res.data;
  },

  async getNotifications(): Promise<{ total: number; unread_count: number; items: any[] }> {
    const res = await apiClient.get('/notifications');
    return res.data;
  },

  async markNotificationRead(id: string): Promise<any> {
    const res = await apiClient.post(`/notifications/${id}/read`);
    return res.data;
  },

  // System Health
  async getHealth(): Promise<SystemHealth> {
    const res = await apiClient.get<SystemHealth>('/health');
    return res.data;
  },

  async getAiHealth(): Promise<AiHealth> {
    const res = await apiClient.get<AiHealth>('/health/ai');
    return res.data;
  },

  // Crop Diagnosis
  async diagnoseCrop(
    file: File,
    crop?: string,
    symptoms?: string,
    language: string = 'en',
    context?: DiagnosisContextPayload
  ): Promise<CropDiagnosisResponse> {
    const formData = new FormData();
    formData.append('file', file);
    if (crop) formData.append('crop', crop);
    if (symptoms) formData.append('symptoms', symptoms);
    formData.append('language', language);
    if (context) {
      if (context.district) formData.append('district', context.district);
      if (context.crop_age) formData.append('crop_age', context.crop_age);
      if (context.growth_stage) formData.append('growth_stage', context.growth_stage);
      if (context.affected_part) formData.append('affected_part', context.affected_part);
      if (context.symptoms_duration) formData.append('symptoms_duration', context.symptoms_duration);
      if (context.is_spreading) formData.append('is_spreading', context.is_spreading);
      if (context.recent_weather_irrigation) {
        formData.append('recent_weather_irrigation', context.recent_weather_irrigation);
      }
    }

    const res = await apiClient.post<CropDiagnosisResponse>('/diagnose', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      }
    });
    return res.data;
  },

  async submitScanFeedback(
    scanId: string,
    payload: ScanFeedbackPayload
  ): Promise<ScanFeedbackResponse> {
    const res = await apiClient.post<ScanFeedbackResponse>(`/scans/${scanId}/feedback`, payload);
    return res.data;
  },

  // Scan History
  async getScans(params?: {
    crop?: string;
    search?: string;
    plant_status?: string;
    limit?: number;
    offset?: number;
  }): Promise<ScanListResponse> {
    const res = await apiClient.get<ScanListResponse>('/scans', { params });
    return res.data;
  },

  async getScan(id: string): Promise<CropDiagnosisResponse> {
    const res = await apiClient.get<CropDiagnosisResponse>(`/scans/${id}`);
    return res.data;
  },

  async deleteScan(id: string): Promise<{ message: string; id: string }> {
    const res = await apiClient.delete<{ message: string; id: string }>(`/scans/${id}`);
    return res.data;
  },

  // Farming Assistant
  async sendChatMessage(payload: ChatRequest): Promise<ChatResponse> {
    const res = await apiClient.post<ChatResponse>('/chat', payload);
    return res.data;
  },

  // Smart Irrigation Advisor
  async getIrrigationAdvice(payload: IrrigationRequest): Promise<IrrigationResponse> {
    const res = await apiClient.post<IrrigationResponse>('/irrigation/advice', payload);
    return res.data;
  },

  // Monetization Pillar A: Subscription & Payments
  async getPlans(): Promise<any[]> {
    const res = await apiClient.get('/payments/plans');
    return res.data;
  },

  async subscribePlan(payload: any): Promise<any> {
    const res = await apiClient.post('/payments/subscribe', payload);
    return res.data;
  },

  // Monetization Pillar B: Chemical Dosage Calculator & Dealer Leads
  async calculateDosage(payload: any): Promise<any> {
    const res = await apiClient.post('/dosage/calculate', payload);
    return res.data;
  },

  async getDealers(district?: string): Promise<any[]> {
    const res = await apiClient.get('/dosage/dealers', { params: { district } });
    return res.data;
  },

  async connectDealer(payload: any): Promise<any> {
    const res = await apiClient.post('/dosage/leads', payload);
    return res.data;
  },

  // Monetization Pillar C: WhatsApp Bot Gateway
  async getWhatsAppBotInfo(): Promise<any> {
    const res = await apiClient.get('/whatsapp/bot-info');
    return res.data;
  },

  // Monetization Pillar D: Agri-Lending & Insurance Risk Certificate
  async assessEnterpriseRisk(payload: any): Promise<any> {
    const res = await apiClient.post('/enterprise/crop-health-assessment', payload);
    return res.data;
  }
};
