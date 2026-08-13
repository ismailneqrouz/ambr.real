import { OpsNav } from "@/components/operations/OpsNav";

// Wraps every Execution OS surface with the section sub-navigation.
export default function OperationsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div>
      <OpsNav />
      {children}
    </div>
  );
}
