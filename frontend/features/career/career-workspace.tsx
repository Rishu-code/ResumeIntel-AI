import { GoalsPanel } from "@/features/career/goals-panel";
import { ProfileForm } from "@/features/career/profile-form";
import { RoadmapPanel } from "@/features/career/roadmap-panel";

export function CareerWorkspace() {
  return (
    <div className="flex flex-col gap-10">
      <ProfileForm />
      <RoadmapPanel />
      <GoalsPanel />
    </div>
  );
}
