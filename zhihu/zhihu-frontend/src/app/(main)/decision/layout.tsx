import { ModuleSubNav } from "@/components/ui/ModuleSubNav";

export default function Layout({ children }: { children: React.ReactNode }) {
  return <ModuleSubNav module="decision">{children}</ModuleSubNav>;
}
