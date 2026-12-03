import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';
import { IrrigationResponse, ScanListItem } from '../types';
import {
  Camera,
  MessageSquare,
  CloudRain,
  History,
  AlertTriangle,
  ArrowRight,
  ShieldCheck,
  Thermometer,
  Droplets,
  Wind,
  Stethoscope,
  MessageCircle,
  CheckCircle2,
} from 'lucide-react';

export const Dashboard: React.FC = () => {
  const { user, isAuthenticated } = useAuth();
  const [recentScans, setRecentScans] = useState<ScanListItem[]>([]);
  const [weatherAdvice, setWeatherAdvice] = useState<IrrigationResponse | null>(null);
  const [loadingScans, setLoadingScans] = useState(true);
  const [loadingWeather, setLoadingWeather] = useState(true);
  const [weatherError, setWeatherError] = useState(false);

  const activeDistrict = user?.district || 'Hyderabad, Sindh';

  useEffect(() => {
    let mounted = true;

    api
      .getScans({ limit: 4 })
      .then((data) => {
        if (mounted) {
          setRecentScans(data.items || []);
        }
      })
      .catch(() => {
        if (mounted) setRecentScans([]);
      })
      .finally(() => {
        if (mounted) setLoadingScans(false);
      });

    api
      .getIrrigationAdvice({
        crop: 'Wheat',
        location: activeDistrict,
        soil_type: 'Loam',
        growth_stage: 'Vegetative',
      })
      .then((data) => {
        if (mounted) {
          setWeatherAdvice(data);
          setWeatherError(false);
        }
      })
      .catch(() => {
        if (mounted) setWeatherError(true);
      })
      .finally(() => {
        if (mounted) setLoadingWeather(false);
      });

    return () => {
      mounted = false;
    };
  }, [activeDistrict]);

  // Derive real farming alerts from live weather & recent scans
  const alerts: Array<{ title: string; detail: string; tone: 'amber' | 'rose' | 'emerald' }> = [];
  if (weatherAdvice) {
    if (weatherAdvice.urgency === 'high') {
      alerts.push({
        title: `Heat / Irrigation Alert (${weatherAdvice.location})`,
        detail: weatherAdvice.watering_advice,
        tone: 'rose',
      });
    } else if (weatherAdvice.urgency === 'hold') {
      alerts.push({
        title: `Rainfall Hold Notice (${weatherAdvice.location})`,
        detail: weatherAdvice.watering_advice,
        tone: 'amber',
      });
    }
  }
  const urgentScans = recentScans.filter(
    (s) => s.urgency === 'high' || s.urgency === 'critical' || s.decision_outcome === 'Uncertain'
  );
  if (urgentScans.length > 0) {
    alerts.push({
      title: `${urgentScans.length} Recent Scan(s) Need Attention`,
      detail: `${urgentScans[0].crop}: ${urgentScans[0].diagnosis_name || 'Review recommended'} — verify with an agronomist if spreading.`,
      tone: 'amber',
    });
  }

  return (
    <div className="space-y-6 pb-16 max-w-6xl mx-auto">
      {/* 1. Welcome & Crop Diagnosis Shortcut */}
      <section className="rounded-3xl bg-gradient-to-br from-agri-900 via-agri-800 to-agri-950 text-white p-6 sm:p-8 shadow-lg">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2 max-w-xl">
            <p className="text-xs font-bold uppercase tracking-wider text-emerald-300">
              {isAuthenticated && user ? `${user.district} • Farmer Workspace` : 'CropSathi AI • Pakistan'}
            </p>
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              {isAuthenticated && user
                ? `Assalam-o-Alaikum, ${user.full_name}`
                : 'Welcome to Your Farm Dashboard'}
            </h1>
            <p className="text-xs sm:text-sm text-emerald-100 leading-relaxed">
              Capture a leaf photo for AI pathology guidance, check live weather for irrigation, or consult an agricultural expert.
            </p>
          </div>

          <Link
            to="/app?tab=diagnose"
            className="min-h-[52px] inline-flex items-center justify-center gap-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold px-6 py-3.5 rounded-2xl shadow-md transition text-sm sm:text-base shrink-0"
          >
            <Camera className="w-5 h-5" />
            <span>Diagnose Crop Leaf</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </section>

      {/* 2. Crop Management Shortcuts */}
      <section aria-label="Crop Management Shortcuts" className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
        <Link
          to="/app?tab=diagnose"
          className="min-h-[88px] bg-white hover:border-emerald-400 border border-slate-200 rounded-2xl p-4 flex flex-col justify-between transition shadow-2xs"
        >
          <Camera className="w-6 h-6 text-emerald-700" />
          <div>
            <div className="text-sm font-bold text-slate-900">AI Leaf Doctor</div>
            <div className="text-[11px] text-slate-500">Upload or take photo</div>
          </div>
        </Link>

        <Link
          to="/app?tab=irrigation"
          className="min-h-[88px] bg-white hover:border-sky-400 border border-slate-200 rounded-2xl p-4 flex flex-col justify-between transition shadow-2xs"
        >
          <CloudRain className="w-6 h-6 text-sky-600" />
          <div>
            <div className="text-sm font-bold text-slate-900">Smart Irrigation</div>
            <div className="text-[11px] text-slate-500">Live Open-Meteo advice</div>
          </div>
        </Link>

        <Link
          to="/app?tab=assistant"
          className="min-h-[88px] bg-white hover:border-agri-400 border border-slate-200 rounded-2xl p-4 flex flex-col justify-between transition shadow-2xs"
        >
          <MessageSquare className="w-6 h-6 text-agri-700" />
          <div>
            <div className="text-sm font-bold text-slate-900">Farming Assistant</div>
            <div className="text-[11px] text-slate-500">Urdu, Sindhi & English</div>
          </div>
        </Link>

        <Link
          to="/app?tab=history"
          className="min-h-[88px] bg-white hover:border-slate-400 border border-slate-200 rounded-2xl p-4 flex flex-col justify-between transition shadow-2xs"
        >
          <History className="w-6 h-6 text-slate-700" />
          <div>
            <div className="text-sm font-bold text-slate-900">Scan History</div>
            <div className="text-[11px] text-slate-500">Past records & feedback</div>
          </div>
        </Link>
      </section>

      {/* 3. Live Weather Summary + Farming Alerts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Live Weather Summary */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-4 shadow-2xs">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
              <CloudRain className="w-5 h-5 text-sky-600" />
              <span>Weather Summary ({activeDistrict})</span>
            </h2>
            <Link to="/app?tab=irrigation" className="text-xs font-bold text-sky-700 hover:underline">
              Full Advisor →
            </Link>
          </div>

          {loadingWeather ? (
            <div className="animate-pulse space-y-3">
              <div className="h-12 bg-slate-100 rounded-xl" />
              <div className="h-8 bg-slate-100 rounded-xl w-3/4" />
            </div>
          ) : weatherError || !weatherAdvice?.weather_summary ? (
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-600">
              Live weather telemetry is currently unavailable. Check your connection or open the Smart Irrigation tab to retry.
            </div>
          ) : (
            <div className="space-y-3">
              <div className="grid grid-cols-3 gap-2.5 text-center">
                <div className="p-3 rounded-xl bg-amber-50 border border-amber-100">
                  <Thermometer className="w-4 h-4 text-amber-600 mx-auto mb-1" />
                  <div className="text-base font-extrabold text-slate-900">
                    {weatherAdvice.weather_summary.temperature_c ?? '--'}°C
                  </div>
                  <div className="text-[10px] text-slate-500">Temp</div>
                </div>
                <div className="p-3 rounded-xl bg-sky-50 border border-sky-100">
                  <Droplets className="w-4 h-4 text-sky-600 mx-auto mb-1" />
                  <div className="text-base font-extrabold text-slate-900">
                    {weatherAdvice.weather_summary.relative_humidity_pct ?? '--'}%
                  </div>
                  <div className="text-[10px] text-slate-500">Humidity</div>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200">
                  <Wind className="w-4 h-4 text-slate-600 mx-auto mb-1" />
                  <div className="text-base font-extrabold text-slate-900">
                    {weatherAdvice.weather_summary.precipitation_mm ?? 0} mm
                  </div>
                  <div className="text-[10px] text-slate-500">Rain</div>
                </div>
              </div>
              <p className="text-xs text-slate-700 leading-relaxed bg-slate-50 p-3 rounded-xl border border-slate-100">
                {weatherAdvice.watering_advice}
              </p>
            </div>
          )}
        </section>

        {/* Farming Alerts */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-4 shadow-2xs">
          <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-amber-500" />
            <span>Farming Alerts</span>
          </h2>

          {alerts.length > 0 ? (
            <div className="space-y-3">
              {alerts.map((al, idx) => (
                <div
                  key={idx}
                  className={`p-3.5 rounded-xl border text-xs space-y-1 ${
                    al.tone === 'rose'
                      ? 'bg-rose-50 border-rose-200 text-rose-900'
                      : 'bg-amber-50 border-amber-200 text-amber-950'
                  }`}
                >
                  <div className="font-bold">{al.title}</div>
                  <p className="leading-relaxed opacity-90">{al.detail}</p>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-4 rounded-xl bg-emerald-50/70 border border-emerald-200 text-xs text-emerald-900 flex items-start gap-2.5">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
              <div>
                <div className="font-bold">No Urgent Field Alerts</div>
                <p className="mt-0.5 text-emerald-800">
                  Weather and recent scan records show no immediate weather-hold or critical disease alerts.
                </p>
              </div>
            </div>
          )}
        </section>
      </div>

      {/* 4. Recent Diagnosis History + Expert Consultation Entry Point */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="lg:col-span-2 bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 space-y-4 shadow-2xs">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-extrabold text-slate-900 flex items-center gap-2">
              <History className="w-5 h-5 text-agri-700" />
              <span>Recent Diagnosis History</span>
            </h2>
            <Link to="/app?tab=history" className="text-xs font-bold text-agri-700 hover:underline">
              View All →
            </Link>
          </div>

          {loadingScans ? (
            <div className="space-y-3 animate-pulse">
              <div className="h-14 bg-slate-100 rounded-xl" />
              <div className="h-14 bg-slate-100 rounded-xl" />
            </div>
          ) : recentScans.length === 0 ? (
            <div className="p-6 text-center rounded-2xl bg-slate-50 border border-dashed border-slate-300 space-y-2">
              <p className="text-xs sm:text-sm font-semibold text-slate-700">No crop scans recorded yet.</p>
              <Link
                to="/app?tab=diagnose"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-agri-800 text-white text-xs font-bold"
              >
                <Camera className="w-4 h-4" /> Start Your First Scan
              </Link>
            </div>
          ) : (
            <div className="space-y-2.5">
              {recentScans.map((scan) => (
                <Link
                  key={scan.id}
                  to="/app?tab=history"
                  className="flex items-center justify-between gap-3 p-3 rounded-xl border border-slate-200 hover:border-agri-400 transition"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    {scan.image_data ? (
                      <img
                        src={scan.image_data}
                        alt={scan.crop}
                        className="w-12 h-12 rounded-lg object-cover border border-slate-200 shrink-0"
                      />
                    ) : (
                      <div className="w-12 h-12 rounded-lg bg-slate-100 flex items-center justify-center text-slate-400 shrink-0">
                        <Camera className="w-5 h-5" />
                      </div>
                    )}
                    <div className="min-w-0">
                      <div className="text-sm font-bold text-slate-900 truncate">
                        {scan.diagnosis_name || 'Diagnosis Recorded'}
                      </div>
                      <div className="text-xs text-slate-500">
                        {scan.crop} • {scan.decision_outcome || 'AI Guidance'}
                      </div>
                    </div>
                  </div>
                  <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 shrink-0">
                    {scan.urgency}
                  </span>
                </Link>
              ))}
            </div>
          )}
        </section>

        {/* Expert Consultation Entry Point */}
        <section className="bg-emerald-950 text-white rounded-2xl p-5 sm:p-6 flex flex-col justify-between gap-4 shadow-md">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-800 text-emerald-200 text-[11px] font-bold">
              <Stethoscope className="w-3.5 h-3.5" />
              <span>Expert Consultation</span>
            </div>
            <h2 className="text-lg font-extrabold">Need Qualified Agronomist Help?</h2>
            <p className="text-xs text-emerald-100 leading-relaxed">
              For uncertain diagnoses or critical field outbreaks, consult our AI assistant, connect via WhatsApp, or review expert-verified crop records.
            </p>
          </div>

          <div className="space-y-2.5">
            <Link
              to="/app?tab=assistant"
              className="w-full min-h-[44px] inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs transition"
            >
              <MessageSquare className="w-4 h-4" /> Ask Farming Assistant
            </Link>
            <Link
              to="/expert"
              className="w-full min-h-[44px] inline-flex items-center justify-center gap-2 rounded-xl bg-white/10 hover:bg-white/20 text-white font-semibold text-xs border border-white/15 transition"
            >
              <ShieldCheck className="w-4 h-4" /> Expert Knowledge Panel
            </Link>
            <a
              href="https://wa.me/923001234567?text=Assalam-o-Alaikum%20CropSathi!%20I%20need%20expert%20crop%20advice."
              target="_blank"
              rel="noopener noreferrer"
              className="w-full min-h-[44px] inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-800 hover:bg-emerald-700 text-emerald-100 font-semibold text-xs transition"
            >
              <MessageCircle className="w-4 h-4" /> WhatsApp Agronomist Bot
            </a>
          </div>
        </section>
      </div>
    </div>
  );
};
