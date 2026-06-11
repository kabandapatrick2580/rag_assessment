import {
  LayoutDashboard,
  MessageSquareText,
  FileText,
  HelpCircle,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  /** Match exactly (for index "/") vs. prefix match. */
  end?: boolean;
  description: string;
}

export const NAV_ITEMS: NavItem[] = [
  {
    label: "Dashboard",
    to: "/",
    icon: LayoutDashboard,
    end: true,
    description: "Overview & analytics",
  },
  {
    label: "Knowledge Assistant",
    to: "/chat",
    icon: MessageSquareText,
    description: "Ask grounded questions",
  },
  {
    label: "Documents",
    to: "/documents",
    icon: FileText,
    description: "Manage the knowledge base",
  },
  {
    label: "Unanswered Questions",
    to: "/admin",
    icon: HelpCircle,
    description: "Resolve knowledge gaps",
  },
];
