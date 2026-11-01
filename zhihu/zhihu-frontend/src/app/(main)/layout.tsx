import TopNav from "@/components/ui/TopNav";
import MobileTabBar from "@/components/ui/MobileTabBar";
import { ArticleProvider } from "@/context/ArticleContext";

export default function MainLayout({ children }: { children: React.ReactNode }) {
  return (
    <ArticleProvider>
      <div className="min-h-screen bg-[var(--color-bg)]">
        <TopNav />
        <main className="mx-auto w-full max-w-[1080px] px-4 pb-24 pt-8 sm:px-6 md:pb-12 md:pt-10">{children}</main>
        <MobileTabBar />
      </div>
    </ArticleProvider>
  );
}
