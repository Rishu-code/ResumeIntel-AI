import { BarChart3, FileText, Gauge, LayoutDashboard, Settings, Target } from "lucide-react";

export interface DashboardNavItem {
  label: string;
  /** Undefined means the destination is planned and the item is shown disabled. */
  href?: string;
  icon: typeof LayoutDashboard;
}

export const dashboardNav: DashboardNavItem[] = [
  { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
  { label: "Resumes", href: "/dashboard/resumes", icon: FileText },
  { label: "Job matches", href: "/dashboard/jobs", icon: Target },
  { label: "Skill gaps", icon: Gauge },
  { label: "Progress", icon: BarChart3 },
  { label: "Settings", icon: Settings },
];
