import { NextRequest, NextResponse } from "next/server";

const backend = process.env.CLINICFLOW_API_URL ?? "http://127.0.0.1:8000";

async function proxy(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const target = new URL(`/api/${path.join("/")}/${request.nextUrl.search}`, backend);
  const headers = new Headers(request.headers);
  headers.delete("host");
  headers.delete("connection");
  const response = await fetch(target, { method: request.method, headers, body: ["GET", "HEAD"].includes(request.method) ? undefined : await request.text(), cache: "no-store" });
  return new NextResponse(response.body, { status: response.status, headers: { "content-type": response.headers.get("content-type") ?? "application/json" } });
}

export { proxy as GET, proxy as POST, proxy as PATCH, proxy as DELETE };
