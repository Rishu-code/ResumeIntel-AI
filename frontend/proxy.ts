import { NextResponse, type NextRequest } from "next/server";

/**
 * First line of defence for protected routes: without a session cookie, send the visitor to login.
 * Presence is not proof of a valid session. The dashboard layout asks the API to validate the
 * session on every render, so an expired or forged cookie is still rejected.
 */
export function proxy(request: NextRequest) {
  if (request.cookies.has("sessionid")) {
    return NextResponse.next();
  }
  const login = request.nextUrl.clone();
  login.pathname = "/login";
  login.search = `?next=${encodeURIComponent(request.nextUrl.pathname)}`;
  return NextResponse.redirect(login);
}

export const config = {
  matcher: ["/dashboard/:path*"],
};
