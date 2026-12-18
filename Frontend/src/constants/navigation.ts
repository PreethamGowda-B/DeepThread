export interface NavItemConfig {
  href: string;
  label: string;
  iconName: string;
}

export const REQUIRED_NAV_ROUTES: NavItemConfig[] = [
  { href: '/', label: 'Dashboard', iconName: 'LayoutDashboard' },
  { href: '/new', label: 'New Research', iconName: 'PlusCircle' },
  { href: '/control-room', label: 'Research Control Room', iconName: 'Activity' },
  { href: '/evidence', label: 'Evidence Explorer', iconName: 'FileSearch' },
  { href: '/analysis', label: 'Specialist Findings', iconName: 'BookOpen' },
  { href: '/debate', label: 'Critic Review', iconName: 'ShieldCheck' },
  { href: '/report', label: 'Final Report', iconName: 'FileText' },
  { href: '/history', label: 'Research History', iconName: 'History' },
];
