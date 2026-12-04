"""Local HTTP transport boundaries, independent of endpoints and application rules."""
import json
import re
from urllib.parse import urlsplit
from starlette.responses import JSONResponse

MAX_BODY = 32768
MAX_XML_BODY = 2 * 1024 * 1024


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicitní klíč JSON.')
        result[key] = value
    return result


class LocalTransport:
    def __init__(self, app, port, external_origin=''):
        self.app = app
        self.hosts = {f'127.0.0.1:{port}', f'localhost:{port}', f'my-red-star.localhost:{port}'}
        # Caddy preserves Host and Origin while forwarding the named local site.
        self.hosts.update({'my-red-star.localhost', 'my-red-star.localhost:80'})
        self.origins = {'http://' + host for host in self.hosts}
        if external_origin:
            url = urlsplit(external_origin)
            if (url.scheme not in ('http', 'https') or not url.hostname
                    or url.username is not None or url.password is not None
                    or url.path or url.query or url.fragment
                    or any(c.isspace() for c in external_origin)
                    or '*' in external_origin):
                raise ValueError('SERVER_EXTERNAL_ORIGIN musí být přesný HTTP(S) origin bez cesty.')
            url.port  # Reject malformed ports before starting the server.
            self.hosts.add(url.netloc)
            self.origins.add(external_origin)

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await self.app(scope, receive, send)
        headers = {k.decode().lower(): v.decode() for k, v in scope['headers']}

        async def reject(status, message):
            await JSONResponse({'error': message}, status_code=status)(scope, receive, send)

        if headers.get('host') not in self.hosts:
            return await reject(403, 'Používej lokální adresu serveru.')
        if headers.get('origin') not in (None, *self.origins):
            return await reject(403, 'Požadavky z cizích webových stránek nejsou povoleny.')
        if scope['method'] in ('POST', 'PATCH', 'PUT', 'DELETE'):
            deleting = scope['method'] == 'DELETE'
            if not deleting and headers.get('content-type', '').split(';')[0].strip() != 'application/json':
                return await reject(415, 'Použij Content-Type: application/json.')
            chunks = []
            size = 0
            xml_window = scope['method'] in ('POST', 'PUT') and re.fullmatch(r'/page/[0-9]+/window/[0-9]+/(xml|composition/proposal)', scope['path'])
            limit = MAX_XML_BODY if xml_window else MAX_BODY
            while True:
                event = await receive()
                if event['type'] == 'http.disconnect':
                    return
                data = event.get('body', b'')
                size += len(data)
                if size > limit:
                    return await reject(413, 'XML požadavek je příliš velký (limit 2 MiB).' if xml_window
                                        else 'Požadavek je příliš velký (limit 32 KiB).')
                chunks.append(data)
                if not event.get('more_body', False):
                    break
            body = b''.join(chunks)
            if deleting:
                if body:
                    return await reject(400, 'DELETE posílej bez těla; objekt určuje ID v URL.')
            else:
                try:
                    json.loads(body, object_pairs_hook=unique_object,
                               parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
                except (ValueError, UnicodeError):
                    return await reject(400, 'Neplatné JSON tělo.')
            delivered = False
            original_receive = receive

            async def replay():
                nonlocal delivered
                if not delivered:
                    delivered = True
                    return {'type': 'http.request', 'body': body, 'more_body': False}
                return await original_receive()
            receive = replay

        async def response(message):
            if message['type'] == 'http.response.start':
                response_headers = message.setdefault('headers', [])
                if not any(name.lower() == b'cache-control' for name, _ in response_headers):
                    response_headers.append((b'cache-control', b'no-store'))
                response_headers.append((b'x-content-type-options', b'nosniff'))
            await send(message)
        await self.app(scope, receive, response)
