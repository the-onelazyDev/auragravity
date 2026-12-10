export const config = {
  matcher: ['/'],
};

export default function middleware(request) {
  const host = (request.headers.get('host') || '').split(':')[0].toLowerCase();
  const m = host.match(/^([a-z0-9][a-z0-9-]{2,31})\.auragravity\.in$/);

  if (m && m[1] !== 'www') {
    const dest = new URL(`/api/site-render?slug=${encodeURIComponent(m[1])}`, request.url);
    return new Response(null, {
      status: 200,
      headers: {
        'x-middleware-rewrite': dest.toString(),
      },
    });
  }

  return new Response(null, {
    status: 200,
    headers: {
      'x-middleware-next': '1',
    },
  });
}
