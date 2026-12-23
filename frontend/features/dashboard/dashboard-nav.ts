import {
  BarChart3,
  BookOpen,
  Briefcase,
  FileText,
  Gauge,
  GitBranch,
  Globe,
  LayoutDashboard,
  Mail,
  MessageSquare,
  Mic,
  Settings,
  Target,
  UserCheck,
} from "lucide-react";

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
  { label: "Career", href: "/dashboard/career", icon: Briefcase },
  { label: "Mock interviews", href: "/dashboard/interviews", icon: Mic },
  { label: "Interview practice", href: "/dashboard/interviews/practice", icon: MessageSquare },
  { label: "Recruiter simulation", href: "/dashboard/recruiter", icon: UserCheck },
  { label: "Cover letters", href: "/dashboard/cover-letters", icon: Mail },
  { label: "Portfolio check", href: "/dashboard/portfolio", icon: Globe },
  { label: "GitHub profile", href: "/dashboard/github", icon: GitBranch },
  { label: "Knowledge base", href: "/dashboard/knowledge", icon: BookOpen },
  { label: "Skill gaps", icon: Gauge },
  { label: "Progress", icon: BarChart3 },
  { label: "Settings", icon: Settings },
];
