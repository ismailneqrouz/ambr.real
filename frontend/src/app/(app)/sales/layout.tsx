import { SalesNav } from "@/components/sales/SalesNav";

// Wraps every Sales surface with the section sub-navigation.
export default function SalesLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <SalesNav />
      {children}
    </div>
  );
}
