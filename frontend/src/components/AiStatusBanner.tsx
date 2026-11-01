import React, { useState, useEffect } from 'react';
import { api } from '../services/api';
import { AiHealth } from '../types';
import { CheckCircle2 } from 'lucide-react';

export const AiStatusBanner: React.FC = () => {
  const [aiStatus, setAiStatus] = useState<AiHealth | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    api.getAiHealth()
      .then(data => {
        if (mounted) {
          setAiStatus(data);
          setLoading(false);
        }
      })
      .catch(() => {
        if (mounted) setLoading(false);
      });
    return () => { mounted = false; };
  }, []);

  if (loading || !aiStatus || !aiStatus.is_configured) return null;

  return (
    <div className="bg-emerald-50 border-b border-emerald-200 px-4 py-2 text-xs text-emerald-800 flex items-center justify-between">
      <div className="max-w-7xl mx-auto w-full flex items-center justify-between">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
          <span>
            <strong className="font-semibold">AI Vision Active:</strong> Multimodal crop disease diagnosis connected.
          </span>
        </div>
        <span className="hidden sm:inline-block bg-emerald-100 text-emerald-700 font-medium px-2 py-0.5 rounded-full text-[11px]">
          Google Gemini Powered
        </span>
      </div>
    </div>
  );
};
