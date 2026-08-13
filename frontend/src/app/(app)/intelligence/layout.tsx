import { IntelNav } from "@/components/intelligence/IntelNav";

// Wraps every Sales Intelligence surface with the section sub-navigation.
export default function IntelligenceLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <IntelNav />
      {children}
    </div>
  );
}
