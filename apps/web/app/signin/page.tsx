import type { Metadata } from "next";

import { signIn } from "@/auth";
import { primaryButton } from "@/components/styles";

export const metadata: Metadata = { title: "Sign in" };

export default function SignInPage() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-6">
      <h1 className="text-3xl font-semibold">Hearback</h1>
      <form
        action={async () => {
          "use server";
          await signIn("google", { redirectTo: "/" });
        }}
      >
        <button type="submit" className={primaryButton}>
          Sign in with Google
        </button>
      </form>
    </main>
  );
}
