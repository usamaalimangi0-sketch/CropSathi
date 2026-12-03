import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import {
  User,
  Sprout,
  Clock,
  Stethoscope,
  Bell,
  CheckCircle2,
  AlertCircle,
  Plus,
} from 'lucide-react';

type EcoTab = 'profile' | 'crops' | 'timeline' | 'consultations';

export const FarmerEcosystemPage: React.FC = () => {
  const { isAuthenticated, openAuthModal } = useAuth();
  const [tab, setTab] = useState<EcoTab>('profile');
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Profile state
  const [fullName, setFullName] = useState('');
  const [district, setDistrict] = useState('');
  const [village, setVillage] = useState('');
  const [farmSize, setFarmSize] = useState('');
  const [prefLang, setPrefLang] = useState('en');
  const [locationConsent, setLocationConsent] = useState(false);
  const [notificationConsent, setNotificationConsent] = useState(true);

  // Farms & Crops
  const [crops, setCrops] = useState<any[]>([]);
  const [newFieldName, setNewFieldName] = useState('');
  const [newCropName, setNewCropName] = useState('Cotton');
  const [newGrowthStage, setNewGrowthStage] = useState('Vegetative');

  // Timeline
  const [timeline, setTimeline] = useState<any[]>([]);

  // Consultations & Notifications
  const [consultations, setConsultations] = useState<any[]>([]);
  const [experts, setExperts] = useState<any[]>([]);
  const [notifications, setNotifications] = useState<any[]>([]);
  const [consultCrop, setConsultCrop] = useState('Cotton');
  const [consultDesc, setConsultDesc] = useState('');

  const loadAll = async () => {
    if (!isAuthenticated) return;
    setLoading(true);
    setError(null);
    try {
      const [prof, cropRes, tlRes, consRes, expRes, notifRes] = await Promise.all([
        api.getFarmerProfile(),
        api.getCropRecords(),
        api.getHealthTimeline(),
        api.getConsultations(),
        api.getVerifiedExperts(),
        api.getNotifications(),
      ]);
      setFullName(prof.full_name || '');
      setDistrict(prof.district || '');
      setVillage(prof.village || '');
      setFarmSize(prof.farm_size_acres ? String(prof.farm_size_acres) : '');
      setPrefLang(prof.preferred_language || 'en');
      setLocationConsent(Boolean(prof.location_consent));
      setNotificationConsent(prof.notification_consent !== false);
      setCrops(cropRes.items || []);
      setTimeline(tlRes.items || []);
      setConsultations(consRes.items || []);
      setExperts(expRes.items || []);
      setNotifications(notifRes.items || []);
    } catch {
      setError('Could not load farmer ecosystem data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [isAuthenticated]);

  if (!isAuthenticated) {
    return (
      <div className="max-w-xl mx-auto bg-white rounded-3xl border border-slate-200 p-8 text-center space-y-4 my-8">
        <User className="w-10 h-10 text-agri-700 mx-auto" />
        <h1 className="text-xl font-extrabold text-slate-900">Sign In for Farm Management & Expert Support</h1>
        <p className="text-xs sm:text-sm text-slate-600">
          Manage your private farm and crop records, view your crop health timeline, submit expert consultations, and receive notifications.
        </p>
        <button
          type="button"
          onClick={() => openAuthModal('login')}
          className="px-6 py-3 rounded-xl bg-agri-800 hover:bg-agri-900 text-white text-sm font-bold"
        >
          Sign In / Create Account
        </button>
      </div>
    );
  }

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await api.updateFarmerProfile({
        full_name: fullName,
        district,
        village: village || null,
        farm_size_acres: farmSize ? parseFloat(farmSize) : null,
        preferred_language: prefLang,
        location_consent: locationConsent,
        notification_consent: notificationConsent,
      });
      setMessage('Farmer profile and consent preferences saved.');
    } catch {
      setError('Failed to save profile.');
    }
  };

  const handleAddCrop = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newFieldName.trim()) return;
    setMessage(null);
    setError(null);
    try {
      await api.createCropRecord({
        field_name: newFieldName.trim(),
        crop_name: newCropName,
        growth_stage: newGrowthStage,
      });
      setNewFieldName('');
      setMessage('Crop field record added.');
      await loadAll();
    } catch {
      setError('Failed to add crop record.');
    }
  };

  const handleSubmitConsultation = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!consultDesc.trim()) return;
    setMessage(null);
    setError(null);
    try {
      await api.createConsultation({
        crop_name: consultCrop,
        description: consultDesc.trim(),
      });
      setConsultDesc('');
      setMessage('Consultation request submitted for verified expert review.');
      await loadAll();
    } catch {
      setError('Failed to submit consultation request.');
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-16">
      <div className="bg-white rounded-3xl border border-slate-200 p-6 space-y-4">
        <h1 className="text-2xl font-extrabold text-slate-900">Farmer Management & Expert Ecosystem</h1>

        <div className="flex flex-wrap gap-2">
          {[
            { id: 'profile', label: 'Profile & Consent', icon: User },
            { id: 'crops', label: 'Farms & Crops', icon: Sprout },
            { id: 'timeline', label: 'Health Timeline', icon: Clock },
            { id: 'consultations', label: 'Consultations & Alerts', icon: Stethoscope },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setTab(item.id as EcoTab)}
                className={`min-h-[44px] inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold border transition ${
                  tab === item.id
                    ? 'bg-agri-800 text-white border-agri-800'
                    : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </div>

        {message && (
          <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-900 flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}
        {error && (
          <div role="alert" className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-900 flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </div>

      {loading && <div className="text-center py-8 text-xs text-slate-500">Loading your farm records...</div>}

      {tab === 'profile' && (
        <form onSubmit={handleSaveProfile} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
          <h2 className="text-base font-extrabold text-slate-900">Farmer Profile & Privacy Consent</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block font-bold text-slate-700 mb-1">Full Name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full p-2.5 rounded-xl border border-slate-300" />
            </div>
            <div>
              <label className="block font-bold text-slate-700 mb-1">District</label>
              <input value={district} onChange={(e) => setDistrict(e.target.value)} className="w-full p-2.5 rounded-xl border border-slate-300" />
            </div>
            <div>
              <label className="block font-bold text-slate-700 mb-1">Village / Tehsil</label>
              <input value={village} onChange={(e) => setVillage(e.target.value)} placeholder="Optional" className="w-full p-2.5 rounded-xl border border-slate-300" />
            </div>
            <div>
              <label className="block font-bold text-slate-700 mb-1">Farm Size (Acres)</label>
              <input type="number" step="0.5" value={farmSize} onChange={(e) => setFarmSize(e.target.value)} className="w-full p-2.5 rounded-xl border border-slate-300" />
            </div>
            <div>
              <label className="block font-bold text-slate-700 mb-1">Preferred Language</label>
              <select value={prefLang} onChange={(e) => setPrefLang(e.target.value)} className="w-full p-2.5 rounded-xl border border-slate-300 bg-white">
                <option value="en">English</option>
                <option value="ur">اردو (Urdu)</option>
                <option value="sd">سنڌي (Sindhi)</option>
              </select>
            </div>
          </div>

          <div className="space-y-2 text-xs">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={locationConsent} onChange={(e) => setLocationConsent(e.target.checked)} />
              <span>I consent to storing my farm GPS location for localized weather alerts.</span>
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={notificationConsent} onChange={(e) => setNotificationConsent(e.target.checked)} />
              <span>I consent to receiving expert consultation and crop-weather notifications.</span>
            </label>
          </div>

          <button type="submit" className="px-5 py-2.5 rounded-xl bg-agri-800 hover:bg-agri-900 text-white text-xs font-bold">
            Save Profile
          </button>
        </form>
      )}

      {tab === 'crops' && (
        <div className="space-y-4">
          <form onSubmit={handleAddCrop} className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
            <h2 className="text-base font-extrabold text-slate-900">Add Crop & Field Record</h2>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <input
                value={newFieldName}
                onChange={(e) => setNewFieldName(e.target.value)}
                placeholder="Field name (e.g. North Plot)"
                className="p-2.5 rounded-xl border border-slate-300"
              />
              <select value={newCropName} onChange={(e) => setNewCropName(e.target.value)} className="p-2.5 rounded-xl border border-slate-300 bg-white">
                <option value="Cotton">Cotton</option>
                <option value="Wheat">Wheat</option>
                <option value="Rice">Rice</option>
                <option value="Mango">Mango</option>
              </select>
              <select value={newGrowthStage} onChange={(e) => setNewGrowthStage(e.target.value)} className="p-2.5 rounded-xl border border-slate-300 bg-white">
                <option value="Seedling">Seedling</option>
                <option value="Vegetative">Vegetative</option>
                <option value="Flowering">Flowering</option>
                <option value="Maturity">Maturity</option>
              </select>
            </div>
            <button type="submit" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-agri-800 text-white text-xs font-bold">
              <Plus className="w-4 h-4" /> Add Field Record
            </button>
          </form>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {crops.map((c) => (
              <div key={c.id} className="bg-white rounded-2xl border border-slate-200 p-4 space-y-1 text-xs">
                <div className="font-extrabold text-sm text-slate-900">{c.field_name} — {c.crop_name}</div>
                <div className="text-slate-600">Stage: {c.growth_stage || 'Unspecified'}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'timeline' && (
        <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-3">
          <h2 className="text-base font-extrabold text-slate-900">Crop Health Timeline</h2>
          {timeline.length === 0 ? (
            <p className="text-xs text-slate-500">No diagnoses or expert reviews recorded yet.</p>
          ) : (
            <div className="space-y-3">
              {timeline.map((item) => (
                <div key={`${item.entry_type}-${item.id}`} className="p-4 rounded-xl border border-slate-200 text-xs space-y-1">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-slate-900">{item.crop} — {item.condition}</span>
                    <span className="text-[11px] text-slate-500">{item.timestamp ? new Date(item.timestamp).toLocaleDateString() : ''}</span>
                  </div>
                  <div className="text-slate-600 capitalize">Type: {item.entry_type.replace('_', ' ')}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === 'consultations' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
            <h2 className="text-base font-extrabold text-slate-900">Request Expert Consultation</h2>
            <p className="text-xs text-slate-500">
              Verified active experts on platform: {experts.length}
            </p>
            <form onSubmit={handleSubmitConsultation} className="space-y-3 text-xs">
              <select value={consultCrop} onChange={(e) => setConsultCrop(e.target.value)} className="w-full p-2.5 rounded-xl border border-slate-300 bg-white">
                <option value="Cotton">Cotton</option>
                <option value="Wheat">Wheat</option>
                <option value="Rice">Rice</option>
                <option value="Mango">Mango</option>
              </select>
              <textarea
                rows={3}
                value={consultDesc}
                onChange={(e) => setConsultDesc(e.target.value)}
                placeholder="Describe the crop issue or uncertain diagnosis..."
                className="w-full p-2.5 rounded-xl border border-slate-300"
              />
              <button type="submit" className="px-4 py-2.5 rounded-xl bg-agri-800 text-white font-bold">
                Submit Review Request
              </button>
            </form>

            <div className="space-y-2 pt-2 border-t border-slate-100">
              {consultations.map((c) => (
                <div key={c.id} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs space-y-1">
                  <div className="font-bold">{c.crop_name} ({c.status})</div>
                  <p className="text-slate-600">{c.description}</p>
                  {c.expert_correction && (
                    <div className="text-emerald-800 font-semibold">Expert Feedback: {c.expert_correction}</div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 space-y-4">
            <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
              <Bell className="w-4 h-4 text-amber-500" /> Notifications
            </h2>
            {notifications.length === 0 ? (
              <p className="text-xs text-slate-500">No notifications yet.</p>
            ) : (
              <div className="space-y-2">
                {notifications.map((n) => (
                  <div key={n.id} className="p-3 rounded-xl border border-slate-200 text-xs space-y-1">
                    <div className="font-bold text-slate-900">{n.title}</div>
                    <p className="text-slate-600">{n.message}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
