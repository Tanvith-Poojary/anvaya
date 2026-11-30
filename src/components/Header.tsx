import { Languages, Lock, Unlock, Volume2, VolumeX } from 'lucide-react';
import { LANGUAGE_OPTIONS, UI_TRANSLATIONS } from '../i18n/translations';
import { SupportedLanguage } from '../types/anvaya';

interface HeaderProps {
  language: SupportedLanguage;
  onLanguageChange: (lang: SupportedLanguage) => void;
  speechEnabled: boolean;
  onToggleSpeech: () => void;
  recordsLocked: boolean;
  onToggleRecordsLock: () => void;
  backendHealthy: boolean | null;
}

export function Header({
  language,
  onLanguageChange,
  speechEnabled,
  onToggleSpeech,
  recordsLocked,
  onToggleRecordsLock,
  backendHealthy,
}: HeaderProps) {
  const copy = UI_TRANSLATIONS[language];

  return (
    <header className="app-header">
      <div className="header-inner">
        <div className="brand-block" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 2 }}>
          <svg
            width="168"
            height="48"
            viewBox="8 6 222 64"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            role="img"
            aria-label="ANVAYA"
          >
            <defs>
              <linearGradient id="headerVGrad" x1="82" y1="14" x2="122" y2="54" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stopColor="#00B082" />
                <stop offset="100%" stopColor="#067A89" />
              </linearGradient>
            </defs>
            {/* a */}
            <circle cx="22" cy="42" r="10.2" stroke="#0B304D" strokeWidth="6.2" />
            <path d="M32.2 31.8V52.2" stroke="#0B304D" strokeWidth="6.2" strokeLinecap="round" />
            {/* n */}
            <path d="M47 31.8V52.2" stroke="#0B304D" strokeWidth="6.2" strokeLinecap="round" />
            <path d="M47 41.5A10.2 10.2 0 0 1 67.4 41.5V52.2" stroke="#0B304D" strokeWidth="6.2" strokeLinecap="round" />
            {/* v (uplifting teal care figure) */}
            <circle cx="99.5" cy="15.5" r="6.2" fill="#00AC7E" />
            <path
              d="M79.5 21.5C86.2 23.2 92.2 36.2 99.5 52C106.8 36.2 112.8 23.2 119.5 21.5"
              stroke="url(#headerVGrad)"
              strokeWidth="6.6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {/* a */}
            <circle cx="141" cy="42" r="10.2" stroke="#0B304D" strokeWidth="6.2" />
            <path d="M151.2 31.8V52.2" stroke="#0B304D" strokeWidth="6.2" strokeLinecap="round" />
            {/* y */}
            <path d="M166 31.8V41.5A10.2 10.2 0 0 0 186.4 41.5V31.8" stroke="#0B304D" strokeWidth="6.2" strokeLinecap="round" />
            <path d="M185.2 44.5L175.8 64.5" stroke="#0B304D" strokeWidth="6.2" strokeLinecap="round" />
            {/* a */}
            <circle cx="209.5" cy="42" r="10.2" stroke="#0B304D" strokeWidth="6.2" />
            <path d="M219.7 31.8V52.2" stroke="#0B304D" strokeWidth="6.2" strokeLinecap="round" />
          </svg>
          <p className="brand-tagline" style={{ marginTop: -4 }}>{copy.tagline}</p>
        </div>

        <div className="header-controls">
          <div className="lang-switcher" role="group" aria-label="Language selector">
            {LANGUAGE_OPTIONS.filter((opt) => opt.featured).map((opt) => (
              <button
                key={opt.code}
                type="button"
                className={`lang-btn ${language === opt.code ? 'active' : ''}`}
                onClick={() => onLanguageChange(opt.code)}
                title={`${opt.label} (${opt.code})`}
              >
                {opt.nativeLabel}
              </button>
            ))}
            <label className="lang-select-wrap" title="Choose any Indian regional language">
              <Languages size={15} aria-hidden="true" />
              <select
                aria-label="Regional language selector"
                className={`lang-select ${
                  !LANGUAGE_OPTIONS.find((o) => o.code === language)?.featured ? 'active' : ''
                }`}
                value={language}
                onChange={(e) => onLanguageChange(e.target.value as SupportedLanguage)}
              >
                {LANGUAGE_OPTIONS.map((opt) => (
                  <option key={opt.code} value={opt.code}>
                    {opt.nativeLabel} — {opt.label} ({opt.code})
                  </option>
                ))}
              </select>
            </label>
          </div>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onToggleSpeech}
            aria-label={speechEnabled ? 'Mute spoken replies' : 'Enable spoken replies'}
            title={speechEnabled ? 'Spoken replies ON' : 'Spoken replies OFF'}
          >
            {speechEnabled ? <Volume2 size={16} /> : <VolumeX size={16} />}
            <span>{speechEnabled ? 'Voice On' : 'Muted'}</span>
          </button>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onToggleRecordsLock}
            aria-label={recordsLocked ? 'Unlock beneficiary records' : 'Lock beneficiary records'}
            title={
              recordsLocked
                ? 'Beneficiary records locked (Demo PIN: 1234)'
                : 'Protect beneficiary records with PIN lock'
            }
          >
            {recordsLocked ? <Lock size={15} /> : <Unlock size={15} />}
            <span>{recordsLocked ? 'Locked' : 'Privacy'}</span>
          </button>

          <div
            className="status-pill"
            title={
              backendHealthy === true
                ? 'Backend API and SQLite database connected'
                : backendHealthy === false
                  ? 'Backend API unreachable'
                  : 'Checking backend...'
            }
          >
            <span className={`status-dot ${backendHealthy === false ? 'offline' : ''}`} />
            <span>{backendHealthy === false ? 'Offline' : 'Connected'}</span>
          </div>
        </div>
      </div>
    </header>
  );
}
