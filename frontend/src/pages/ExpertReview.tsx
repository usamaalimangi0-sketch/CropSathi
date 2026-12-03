import React, { useEffect, useState } from 'react';
import { api } from '../services/api';
import { ShieldCheck, CheckCircle2, AlertCircle, BookOpen, RefreshCw } from 'lucide-react';

interface KnowledgeItem {
  id: string;
  record_type: string;
  crop_name: string;
  common_name: string;
  scientific_name?: string;
  symptoms?: string[];
  verified_recommendations?: string[];
  reference_source?: string;
  expert_reviewer?: string;
  verification_date?: string;
  review_status: string;
  is_outdated?: boolean;
}

export const ExpertReviewPage: React.FC = () => {
  const [records, setRecords] = useState<KnowledgeItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [cropFilter, setCropFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [referenceInput, setReferenceInput] = useState('');
  const [feedbackMsg, setFeedbackMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const loadRecords = async () => {
    setLoading(true);
    try {
      const res = await api.getKnowledgeRecords({
        crop_name: cropFilter || undefined,
        review_status: statusFilter || undefined,
      });
      setRecords(res.items || []);
    } catch {
      setErrorMsg('Failed to load agricultural knowledge records.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecords();
  }, [cropFilter, statusFilter]);

  const handleApprove = async (recordId: string) => {
    setErrorMsg(null);
    setFeedbackMsg(null);
    if (!referenceInput.trim()) {
      setErrorMsg('A verified agricultural reference source is required before approval.');
      return;
    }
    try {
      await api.approveKnowledgeRecord(recordId, {
        reference_source: referenceInput.trim(),
      });
      setFeedbackMsg('Record approved and verification date recorded.');
      setSelectedId(null);
      setReferenceInput('');
      await loadRecords();
    } catch (err: any) {
      setErrorMsg(err?.response?.data?.detail || 'Only authorized agronomists/admins can approve records.');
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-16">
      <div className="bg-white rounded-3xl border border-slate-200 p-6 sm:p-8 shadow-xs space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-100 text-emerald-900 text-xs font-bold">
              <ShieldCheck className="w-4 h-4 text-emerald-700" />
              <span>Expert Verification Panel</span>
            </div>
            <h1 className="text-2xl font-extrabold text-slate-900 mt-2">
              Agricultural Knowledge Base & Approval Workflow
            </h1>
            <p className="text-xs sm:text-sm text-slate-600 mt-1">
              Review crop pathology, pest, nutrient, and stress records. Only authorized agronomists or administrators may approve records with verified references.
            </p>
          </div>
          <button
            type="button"
            onClick={loadRecords}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-bold"
          >
            <RefreshCw className="w-3.5 h-3.5" /> Refresh
          </button>
        </div>

        <div className="flex flex-wrap gap-3">
          <select
            value={cropFilter}
            onChange={(e) => setCropFilter(e.target.value)}
            className="text-xs px-3 py-2 rounded-xl border border-slate-300 bg-white"
          >
            <option value="">All Crops</option>
            <option value="Cotton">Cotton</option>
            <option value="Wheat">Wheat</option>
            <option value="Rice">Rice</option>
            <option value="Mango">Mango</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="text-xs px-3 py-2 rounded-xl border border-slate-300 bg-white"
          >
            <option value="">All Review Statuses</option>
            <option value="pending_review">Pending Review</option>
            <option value="approved">Approved</option>
            <option value="outdated">Outdated</option>
          </select>
        </div>

        {errorMsg && (
          <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}
        {feedbackMsg && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{feedbackMsg}</span>
          </div>
        )}
      </div>

      {loading ? (
        <div className="text-center py-10 text-sm text-slate-500">Loading knowledge records...</div>
      ) : (
        <div className="space-y-4">
          {records.map((rec) => (
            <div key={rec.id} className="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-2xs">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-xs font-bold px-2.5 py-0.5 rounded-full bg-agri-100 text-agri-900">
                      {rec.crop_name}
                    </span>
                    <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-slate-100 text-slate-700 capitalize">
                      {rec.record_type.replace('_', ' ')}
                    </span>
                    <span className={`text-xs font-bold px-2.5 py-0.5 rounded-full ${
                      rec.review_status === 'approved'
                        ? 'bg-emerald-100 text-emerald-900'
                        : 'bg-amber-100 text-amber-900'
                    }`}>
                      {rec.review_status}
                    </span>
                  </div>
                  <h2 className="text-base font-extrabold text-slate-900 mt-1.5">
                    {rec.common_name}{' '}
                    {rec.scientific_name && <span className="text-xs font-normal italic text-slate-500">({rec.scientific_name})</span>}
                  </h2>
                </div>

                <button
                  type="button"
                  onClick={() => {
                    setSelectedId(selectedId === rec.id ? null : rec.id);
                    setReferenceInput(rec.reference_source || '');
                  }}
                  className="px-3.5 py-1.5 rounded-xl bg-agri-800 hover:bg-agri-900 text-white text-xs font-semibold self-start"
                >
                  {selectedId === rec.id ? 'Cancel' : 'Review & Approve'}
                </button>
              </div>

              <div className="text-xs text-slate-600 flex items-start gap-1.5">
                <BookOpen className="w-3.5 h-3.5 text-slate-400 shrink-0 mt-0.5" />
                <span>
                  <strong>Reference:</strong> {rec.reference_source || 'None recorded yet'}
                  {rec.expert_reviewer ? ` • Reviewer: ${rec.expert_reviewer}` : ''}
                  {rec.verification_date ? ` • Verified: ${new Date(rec.verification_date).toLocaleDateString()}` : ''}
                </span>
              </div>

              {selectedId === rec.id && (
                <div className="pt-3 border-t border-slate-100 space-y-2">
                  <label className="block text-xs font-bold text-slate-700">
                    Verified Agricultural Reference Source (Required for Approval)
                  </label>
                  <input
                    type="text"
                    value={referenceInput}
                    onChange={(e) => setReferenceInput(e.target.value)}
                    placeholder="e.g. PARC / NARC Wheat Rust Advisory Bulletin, Year"
                    className="w-full text-xs p-2.5 rounded-xl border border-slate-300"
                  />
                  <button
                    type="button"
                    onClick={() => handleApprove(rec.id)}
                    className="px-4 py-2 rounded-xl bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-bold"
                  >
                    Approve & Record Verification Date
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
