export { auth as proxy } from "@/auth";

export const config = {
  // Every page except the landing page, the demo, Auth.js's own routes, and static files.
  matcher: [
    "/((?!welcome|demo|api/auth|_next/static|_next/image|favicon.ico|logos/).*)",
  ],
};
