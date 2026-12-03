import React, { useEffect, useState } from 'react';
import { WifiOff, Wifi } from 'lucide-react';

export const NetworkStatusBanner: React.FC = () => {
  const [isOnline, setIsOnline] = useState<boolean>(
    typeof navigator !== 'undefined' ? navigator.onLine : true
  );
  const [justRestored, setJustRestored] = useState(false);

  useEffect(() => {
    const handleOffline = () => {
      setIsOnline(false);
      setJustRestored(false);
    };
    const handleOnline = () => {
      setIsOnline(true);
      setJustRestored(true);
      setTimeout(() => setJustRestored(false), 3500);
    };

    window.addEventListener('offline', handleOffline);
    window.addEventListener('online', handleOnline);
    return () => {
      window.removeEventListener('offline', handleOffline);
      window.removeEventListener('online', handleOnline);
    };
  }, []);

  if (isOnline && !justRestored) return null;

  return (
    <div
      role={isOnline ? 'status' : 'alert'}
      aria-live="polite"
      className={`px-4 py-2 text-xs font-semibold flex items-center justify-center gap-2 ${
        isOnline
          ? 'bg-emerald-600 text-white'
          : 'bg-rose-700 text-white'
      }`}
    >
      {isOnline ? (
        <>
          <Wifi className="w-4 h-4 shrink-0" />
          <span>Internet connection restored. You can now run AI crop diagnoses and weather checks.</span>
        </>
      ) : (
        <>
          <WifiOff className="w-4 h-4 shrink-0" />
          <span>You are currently offline. AI diagnosis and live weather require an internet connection.</span>
        </>
      )}
    </div>
  );
};
