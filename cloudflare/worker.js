export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);

    if (pathname === "/api" || pathname.startsWith("/api/")) {
      return Response.json(
        { detail: "The API proxy has not been configured yet." },
        { status: 503 },
      );
    }

    return env.ASSETS.fetch(request);
  },
};
