import {
  CalendarClock,
  FileBarChart2,
  Home,
  Mic,
  Users,
} from 'lucide-react';
import { UI_TRANSLATIONS } from '../i18n/translations';
import { AppSection, SupportedLanguage } from '../types/anvaya';

interface NavigationProps {
  activeSection: AppSection;
  onSelectSection: (section: AppSection) => void;
  language: SupportedLanguage;
  pendingFollowUpsCount: number;
}

export function Navigation({
  activeSection,
  onSelectSection,
  language,
  pendingFollowUpsCount,
}: NavigationProps) {
  const navCopy = UI_TRANSLATIONS[language].nav;

  const items: Array<{
    id: AppSection;
    label: string;
    icon: typeof Home;
    badge?: number;
  }> = [
    { id: 'home', label: navCopy.home, icon: Home },
    { id: 'voice', label: navCopy.voice, icon: Mic },
    { id: 'beneficiaries', label: navCopy.beneficiaries, icon: Users },
    {
      id: 'followups',
      label: navCopy.followups,
      icon: CalendarClock,
      badge: pendingFollowUpsCount > 0 ? pendingFollowUpsCount : undefined,
    },
    { id: 'reports', label: navCopy.reports, icon: FileBarChart2 },
  ];

  return (
    <>
      <nav className="desktop-nav" aria-label="Primary navigation">
        <div className="desktop-nav-inner">
          {items.map((item) => {
            const Icon = item.icon;
            const isVoice = item.id === 'voice';
            const isActive = activeSection === item.id;
            return (
              <button
                key={item.id}
                type="button"
                className={`nav-tab ${isVoice ? 'voice-highlight' : ''} ${isActive ? 'active' : ''}`}
                onClick={() => onSelectSection(item.id)}
              >
                <Icon size={18} />
                <span>{item.label}</span>
                {item.badge !== undefined && (
                  <span className="badge badge-warning">{item.badge}</span>
                )}
              </button>
            );
          })}
        </div>
      </nav>

      <nav className="mobile-nav" aria-label="Mobile navigation">
        {items.map((item) => {
          const Icon = item.icon;
          const isVoice = item.id === 'voice';
          const isActive = activeSection === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`mobile-nav-btn ${isVoice ? 'voice-pill' : ''} ${isActive ? 'active' : ''}`}
              onClick={() => onSelectSection(item.id)}
            >
              <Icon size={20} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </>
  );
}
