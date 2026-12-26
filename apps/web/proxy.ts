export { auth as proxy } from "@/auth";

export const config = {
  // Every page except the landing page, Auth.js's own routes, and static files.
  matcher: [
    "/((?!welcome|api/auth|_next/static|_next/image|favicon.ico|logos/).*)",
  ],
};
