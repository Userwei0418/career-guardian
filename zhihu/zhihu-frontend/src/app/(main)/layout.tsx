import { ContentWidth } from "@/components/ui/ContentWidth";
import TopNav from "@/components/ui/TopNav";
import MobileTabBar from "@/components/ui/MobileTabBar";
import { ArticleProvider } from "@/context/ArticleContext";

export default function MainLayout({ children }: { children: React.ReactNode }) {
  return (
    <ArticleProvider>
      <div className="min-h-screen bg-[var(--color-bg)]">
        <TopNav />
        <main className="mx-auto w-full max-w-[1440px] px-4 pb-24 pt-6 sm:px-6 lg:px-8 md:pb-[72px] md:pt-[44px]"><ContentWidth>{children}</ContentWidth></main>
        <MobileTabBar />
      </div>
    </ArticleProvider>
  );
}
