import NextAuth from "next-auth";
import Google from "next-auth/providers/google";
import { NextResponse } from "next/server";

export const { handlers, auth, signIn, signOut } = NextAuth({
  providers: [Google],
  pages: { signIn: "/welcome" },
  callbacks: {
    // Runs in proxy.ts: only signed-in users get past it, everyone else sees the landing page.
    authorized({ auth, request }) {
      if (auth !== null) {
        return true;
      }
      return NextResponse.redirect(new URL("/welcome", request.nextUrl));
    },
    // Runs at sign-in: keep Google's permanent account id in the session cookie.
    jwt({ token, profile }) {
      if (profile?.sub) {
        token.googleSub = profile.sub;
      }
      return token;
    },
    session({ session, token }) {
      // The token is untyped, so tell TypeScript what jwt() above stored.
      session.user.googleSub = token.googleSub as string;
      return session;
    },
  },
});
