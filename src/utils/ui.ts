import { BeneficiaryCategory } from '../types/anvaya';

export function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'AN';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function getCategoryAvatarClass(category: BeneficiaryCategory): string {
  switch (category) {
    case 'maternal_health':
      return 'avatar-maternal';
    case 'child_health':
      return 'avatar-child';
    case 'immunisation':
      return 'avatar-immunisation';
    default:
      return 'avatar-general';
  }
}
