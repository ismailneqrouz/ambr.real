import { AiNav } from "@/components/ai/AiNav";

// Wraps every AI Control Plane surface with the section sub-navigation.
export default function AiControlLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <AiNav />
      {children}
    </div>
  );
}
