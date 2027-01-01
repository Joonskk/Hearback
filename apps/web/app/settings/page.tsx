import type { Metadata } from "next";
import { Suspense } from "react";

import { ProfileForm } from "@/app/settings/profile-form";
import { apiFetch } from "@/lib/api";
import type { UserProfile } from "@/lib/profile";

export const metadata: Metadata = { title: "Settings" };

export default function SettingsPage() {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-col gap-6 px-4 py-10">
      <h1 className="text-4xl">Settings</h1>
      <Suspense fallback={<p className="text-muted">Loading…</p>}>
        <SavedProfile />
      </Suspense>
    </main>
  );
}

async function SavedProfile() {
  const profile = await apiFetch<UserProfile>("/profile");
  return <ProfileForm profile={profile} />;
}
