#!/usr/bin/env python
# -*- coding: utf-8 -*-
# vim:ts=4:sw=4:softtabstop=4:smarttab:expandtab
#
"""Pure Python 2 and 3 in-memory, single document pastebin, with optional clipboard support with some qrcode support
"""

version_tuple = __version_info__ = (0, 0, 3, 'git')
version = version_string = __version__ = '.'.join(map(str, __version_info__))


import logging
import os
import socket
import sys
import time

try:
    if os.environ.get('LAUNCH_BROWSER'):
        import webbrowser
    else:
        raise ImportError
except ImportError:
    webbrowser = None

try:
    import anywsgi
except ImportError:
    anywsgi = None
    from wsgiref.simple_server import make_server

try:
    # Python 3.8 and later
    # py3
    from html import escape
    from urllib.parse import quote, quote_plus, parse_qs
except ImportError:
    from urllib import quote, quote_plus
    # For Python 2 fallback
    def parse_qs(qs, keep_blank_values=False, strict_parsing=False):
        """Python 2 fallback for parse_qs"""
        import cgi
        return cgi.parse_qs(qs, keep_blank_values, strict_parsing)


try:
    import android

    droid = android.Android()
except ImportError:
    android = droid = None

try:
    import segno  # preferred - https://github.com/heuer/segno
except ImportError:
    segno = None

try:
    import pyqrcodeng  # https://github.com/pyqrcode/pyqrcodeNG
except ImportError:
    pyqrcodeng = None

try:
    import xerox  # NOTE use https://github.com/clach04/xerox/
except ImportError:
    xerox = None

is_py3 = sys.version_info >= (3,)

log = logging.getLogger(__name__)
logging.basicConfig()
log.setLevel(level=logging.INFO)
#log.setLevel(level=logging.DEBUG)

def display_console_qrcode_pyqrcodeng(url):
    # NOTE pyqrcodeng could be used for desktop (maybe) web browser launching with locally generated SVG and/or PNG
    qr = pyqrcodeng.create(url)
    """
    print(qr.text())

    print('-' *65)
    text_scale_factor_width = 2
    white_char = u'\u2588'  # Full Block https://www.compart.com/en/unicode/U+2588
    #white_char = '#' # does not work with my phone qrcode scanner/reader
    #white_char = '*' # does not work with my phone qrcode scanner/reader
    black_char = ' '
    print(qr.text().replace('1', black_char * text_scale_factor_width).replace('0', white_char * text_scale_factor_width).encode('cp437'))
    print('-' *65)
    """
    qr.term()  # this "prints" to stdout/tty/console (works for win32)
    # print(qr.terminal())  # this generates ANSI/VT100 escape sequences (not suitable for win32)


def display_console_qrcode_segno(url):
    # NOTE segno could be used for desktop (maybe) web browser launching with locally generated SVG and/or PNG
    qr = segno.make(url)
    # print(dir(qr))
    # print(qr)
    qr.terminal()


display_console_qrcode = None
if pyqrcodeng:
    display_console_qrcode = (
        display_console_qrcode_pyqrcodeng  # note officially unmaintained
    )
if segno:
    display_console_qrcode = display_console_qrcode_segno


def gen_qrcode_url(url, image_size=547):
    """Construct QR generator google URL with max size, from:

    https://chart.googleapis.com/chart? - All infographic URLs start with this root URL, followed by one or more parameter/value pairs. The required and optional parameters are specific to each image; read your image documentation.
        chs - Size of the image in pixels, in the format <width>x<height>
        cht - Type of image: 'qr' means QR code.
        chl - The data to encode. Must be URL-encoded.

    See https://google-developers.appspot.com/chart/infographics/docs/overview
    """
    url = quote(url)
    # url = quote_plus(url)
    image_size_str = '%dx%d' % (image_size, image_size)
    result = 'https://chart.googleapis.com/chart?cht=qr&chs=%s&chl=%s' % (
        image_size_str,
        url,
    )
    return result


# Utility function to guess the IP (as a string) where the server can be
# reached from the outside. Quite nasty problem actually.


def find_ip():
    # we get a UDP-socket for the TEST-networks reserved by IANA.
    # It is highly unlikely, that there is special routing used
    # for these networks, hence the socket later should give us
    # the ip address of the default route.
    # We're doing multiple tests, to guard against the computer being
    # part of a test installation.

    candidates = []
    for test_ip in ["192.0.2.0", "198.51.100.0", "203.0.113.0"]:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((test_ip, 80))
        ip_addr = s.getsockname()[0]
        s.close()
        if ip_addr in candidates:
            return ip_addr
        candidates.append(ip_addr)

    return candidates[0]

class FakeXerox:
    # store/cache locally - no clipboard access
    def __init__(self):
        self.txt = ''

    def copy(self, new_text):
        self.txt = new_text

    def paste(self):
        return self.txt

if xerox is None:
    # no clipboard access, so store/cache locally
    xerox = FakeXerox()


def clipboard_copy(new_text):
    if droid:
        droid.setClipboard(new_text)
    else:
        xerox.copy(new_text)


def clipboard_paste():
    if droid:
        x = droid.getClipboard()
        result = x.result
    else:
        result = xerox.paste()
    return result

def current_timestamp_for_header():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

"""
version:

commit 04f46c6a0708418cb7b96fc563eacae0fbf77674 (HEAD -> master, origin/master, origin/HEAD)
Merge: 540308a bd3de7f
Author: Sangmin, Shim <ssm0123@gmail.com>
Date:   Wed Nov 25 19:43:20 2015 +0900

    Merge pull request #63 from markvantilburg/patch-1

    Update README.md

NOTE .min.js version in that repo is from 2013-07-12
non-min is a litle over a year later. - Both work with clipboard confusion.

from https://github.com/davidshimjs/qrcodejs.git
MIT license

> Browser Compatibility
>
> IE6~10, Chrome, Firefox, Safari, Opera, Mobile Safari, Android, Windows Mobile, ETC.
"""
qr_code_js_filename = 'qrcode.min.js'
#qr_code_js_filename = 'qrcode.js'
f = open(qr_code_js_filename, 'rb')
qrcode_js_bytes = f.read()
f.close()

marked_js_filename = 'marked.umd.js'  # https://cdn.jsdelivr.net/npm/marked/lib/marked.umd.js
if os.path.exists(marked_js_filename):
    f = open(marked_js_filename, 'rb')
    marked_js_bytes = f.read()
    f.close()

bootstrap5_js_filename = 'bootstrap5.1.3.min.css'  # https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css
if os.path.exists(bootstrap5_js_filename):
    f = open(bootstrap5_js_filename, 'rb')
    bootstrap5_js_bytes = f.read()
    f.close()

# TODO consider using PNG instead?
qr_code_svg_filename = 'QR_icon.svg'
f = open(qr_code_svg_filename, 'rb')
qrcode_svg_bytes = f.read()
f.close()

def get_template(template_filename):
    # TODO caching if file has not changed...
    f = open(os.path.join(os.path.dirname(__file__), 'templates', template_filename), 'rb')
    template_string = f.read()
    f.close()
    template_string = template_string.decode('utf-8')
    return template_string

try:
    text_type = unicode  # Python 2
except NameError:
    text_type = str  # Python 3

def to_bytes(value):
    if isinstance(value, bytes):
        return value
    if isinstance(value, text_type):
        return value.encode('utf-8')
    return text_type(value).encode('utf-8')

def respond(start_response, status, body, content_type='text/plain; charset=utf-8'):
    payload = to_bytes(body)
    headers = [
        ('Content-Type', content_type),
        ('Content-Length', str(len(payload))),
    ]
    start_response(status, headers)
    return [payload]

def parse_multipart_form_data(environ, boundary, max_size=None, silent_truncate_uploads=True):
    """Parse multipart/form-data without using cgi module.

    Args:
        environ: WSGI environment dictionary
        boundary: The multipart boundary string
        max_size: Maximum total size to read (optional)

    Returns:
        Dictionary of form fields with filename, content, and other metadata
    """
    input_stream = environ['wsgi.input']
    content_length = int(environ.get('CONTENT_LENGTH', 0))

    # Read the entire body ... maybe
    if max_size:
        expected_read_len = min(content_length, max_size)  # lets just trust Content-Length..
        if expected_read_len != content_length and not silent_truncate_uploads:
            raise NotImplementedError('Payload too large and would be truncated to %r' % (max_size,))  # old message; upload file too large > %r
    else:
        expected_read_len = content_length
    body = input_stream.read(expected_read_len)

    # Parse multipart data
    boundary_bytes = b'--' + boundary.encode('utf-8')
    parts = body.split(boundary_bytes)

    fields = {}

    for part in parts:
        if not part or part == b'--' or part.endswith(b'--'):
            continue

        # Remove leading \r\n if present
        if part.startswith(b'\r\n'):
            part = part[2:]
        if part.endswith(b'\r\n'):
            part = part[:-2]

        # Split headers and body
        if b'\r\n\r\n' in part:
            header_section, body_section = part.split(b'\r\n\r\n', 1)

            # Parse headers
            header_text = header_section.decode('utf-8', errors='replace')
            headers = {}
            for line in header_text.split('\r\n'):
                if ':' in line:
                    key, value = line.split(':', 1)
                    headers[key.strip().lower()] = value.strip()

            # Extract content
            content = body_section

            # Get field name
            name = headers.get('content-disposition', '')
            if 'name=' in name:
                name_parts = name.split('name=')
                if len(name_parts) > 1:
                    name = name_parts[-1].strip().strip('"')

            # Check for filename
            filename = None
            if 'filename=' in headers.get('content-disposition', ''):
                fd_parts = headers['content-disposition'].split('filename=')
                if len(fd_parts) > 1:
                    filename = fd_parts[-1].strip().strip('"')

            # Store field
            field_info = {
                'name': name,
                'content': content,
                'content_type': headers.get('content-type', 'text/plain'),
            }
            if filename:
                field_info['filename'] = filename

            if name not in fields:
                fields[name] = []
            fields[name].append(field_info)

    return fields


MAX_UPLOAD_BYTES = int(os.environ.get('MAX_UPLOAD_BYTES', 1024))  # no error check, if OS var not an integer crash and burn here
def file_upload(environ, start_response):  # TODO append option
    """Example client:
        curl -F "file=@hello.txt;filename=server_file.txt" http://localhost:8080
    """
    content_type = environ.get('CONTENT_TYPE', '')
    if not content_type.lower().startswith('multipart/form-data'):
        return respond(start_response, '400 Bad Request', 'Expected multipart/form-data\n')

    # Extract boundary from content-type
    boundary = ''
    for part in content_type.split(';'):
        part = part.strip()
        if part.startswith('boundary='):
            boundary = part[len('boundary='):].strip('"')
            break

    if not boundary:
        return respond(start_response, '400 Bad Request', 'Missing boundary in content-type\n')

    try:
        #fields = parse_multipart_form_data(environ, boundary, max_size=MAX_UPLOAD_BYTES)
        fields = parse_multipart_form_data(environ, boundary, max_size=MAX_UPLOAD_BYTES, silent_truncate_uploads=False)
    except Exception as exc:
        #import pdb; pdb.set_trace()
        #issubclass(exc.__class__, NotImplementedError)
        return respond(start_response, '400 Bad Request', 'Invalid multipart payload: %s\n' % exc)

    # Find file fields
    file_fields = []
    for name, field_list in fields.items():
        for field in field_list:
            if 'filename' in field:
                file_fields.append(field)

    if not file_fields:
        return respond(start_response, '400 Bad Request', 'No uploaded file fields were provided\n')

    path_info = environ['PATH_INFO']
    if path_info.startswith('/upload_append'):
        append_to_clipboard = True
    else:
        append_to_clipboard = False

    # Process uploaded files
    print('Found %d file(s)' % len(file_fields))
    for file_field in file_fields:
        print('File: %s' % file_field.get('filename', '<unnamed>'))
        print('Size: %d bytes' % len(file_field['content']))
        print('Content-Type: %s' % file_field.get('content_type', 'unknown'))

        total = len(file_field['content'])
        if total > MAX_UPLOAD_BYTES:  # FIXME wrong place
            return respond(start_response, '400 Bad Request', 'upload file too large > %d\n' % (MAX_UPLOAD_BYTES,))

    # if we got here, chunk contains data - needs decoding and potentually newline strippping - we're assuming its a URL for now... not an actual full file upload
    complete_string = file_fields[0]['content'].decode('utf-8')  # TODO review, is hardcoded reasonable?
    complete_string = complete_string.rstrip()  # quick way to strip '\r\n'
    if append_to_clipboard:
        complete_string = clipboard_paste() + '\n' + complete_string
    clipboard_copy(complete_string)

    status = '200 OK'
    response_headers = [
        ('Content-Type', 'text/html; charset=utf-8'),
        ('Cache-Control', 'no-cache'),
        ('X-Content-Type-Options', 'nosniff'),  # no-sniff
    ]
    start_response(status, response_headers)
    result = b'Upload successful'  # FIXME / TODO redirect
    return [result]

def application(environ, start_response):
    status = '200 OK'
    response_headers = [
        ('Content-Type', 'text/html; charset=utf-8'),
        ('Cache-Control', 'no-cache'),
        ('X-Content-Type-Options', 'nosniff'),  # no-sniff
    ]
    # content length?

    path_info = environ['PATH_INFO']
    print('DEBUG entry path_info %r' % path_info) ; sys.stdout.flush()
    if path_info == '/qrcode.min.js':
        response_headers = [
            ('Content-Type', 'text/javascript; charset=utf-8'),
            ('Cache-Control', 'no-cache'),  # revisit this
            ('X-Content-Type-Options', 'nosniff'),  # no-sniff
        ]
        start_response(status, response_headers)
        return [qrcode_js_bytes]
    elif path_info == '/' + bootstrap5_js_filename:
        response_headers = [
            ('Content-Type', 'text/css'),
            ('Cache-Control', 'no-cache'),  # revisit this
            ('X-Content-Type-Options', 'nosniff'),  # no-sniff
        ]
        start_response(status, response_headers)
        return [bootstrap5]
    elif path_info == '/marked.umd.js':
        response_headers = [
            ('Content-Type', 'text/javascript; charset=utf-8'),
            ('Cache-Control', 'no-cache'),  # revisit this
            ('X-Content-Type-Options', 'nosniff'),  # no-sniff
        ]
        start_response(status, response_headers)
        return [marked_js_bytes]
    elif path_info == '/QR_icon.svg':
        response_headers = [
            ('Content-Type', 'image/svg+xml; charset=utf-8'),
            #('Cache-Control', 'no-cache'),  # revisit this
            ('X-Content-Type-Options', 'nosniff'),  # no-sniff
        ]
        start_response(status, response_headers)
        return [qrcode_svg_bytes]
    elif path_info == '/favicon.ico':
        status = '404 NOT FOUND'
        start_response(status, [('Content-Type', 'text/plain')])
        return [status.encode('us-ascii')]
    elif path_info.startswith('/upload'):  # '/upload_append' - at this point, just assume POST
        return file_upload(environ, start_response)
    elif path_info == '/download':
        # https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Content-Disposition
        result = clipboard_paste().encode('utf-8')
        response_headers = [
            ('Content-Type', 'text/plain'), # TODO? + '; charset=utf-8'
            ('Content-Disposition', 'attachment; filename="clipboard_utf8.txt"'),
            #('Cache-Control', 'no-cache'),  # revisit this
            ('X-Content-Type-Options', 'nosniff'),  # no-sniff
            ('Last-Modified', current_timestamp_for_header()),  # TODO could use time of last paste...
            ('Content-Length', '%d' % len(result)),
        ]
        start_response(status, response_headers)
        return [result]
    # else assume update/view clipboard

    # Returns a dictionary in which the values are lists
    get_dict = parse_qs(environ['QUERY_STRING'])

    # POST values
    # the environment variable CONTENT_LENGTH may be empty or missing
    try:
        request_body_size = int(environ.get('CONTENT_LENGTH', 0))
    except (ValueError):
        request_body_size = 0
    # Read POST body
    request_body = environ['wsgi.input'].read(request_body_size)
    """
    log.debug('request_body_size %r', request_body_size)
    if request_body_size:
        print('read with size')
        request_body = environ['wsgi.input'].read(request_body_size)
    else:
        print('read with NO size')
        request_body = environ['wsgi.input'].read()  # seen under Linux, if zero passed in, will read zero bytes!
    """
    log.debug('request_body %r', request_body)
    sys.stdout.flush()  # DEBUG
    if is_py3:
        d = parse_qs(request_body.decode('utf-8'))
    else:
        d = parse_qs(request_body)
    #d = parse_qs(request_body.decode('us-ascii'))  # No change in behavior to above
    log.debug('d %r', d)
    new_clipboard_text = d.get('newtext')
    log.debug('new_clipboard_text %r' % new_clipboard_text)
    log.debug('new_clipboard_text %s' % new_clipboard_text)
    if new_clipboard_text is not None:
        if not is_py3:
            new_clipboard_text = new_clipboard_text[0]
            new_clipboard_text = new_clipboard_text.decode('utf-8')
        log.debug('new_clipboard_text %r' % new_clipboard_text)
        log.debug('new_clipboard_text %s' % new_clipboard_text)
        new_clipboard_text = ''.join(new_clipboard_text)
        new_clipboard_text = new_clipboard_text
        clipboard_copy(new_clipboard_text)
    log.debug('new_clipboard_text %r', new_clipboard_text)
    ###################################################

    clipboard_contents = clipboard_paste()
    log.debug('clipboard contents=%r', clipboard_contents)
    character_count = len(clipboard_contents)
    character_count_str = "{:,} characters".format(character_count)  # NOTE py2.7+ and requires locale to be setup
    character_count_str += " (%d characters)" % character_count
    # TODO stats; byte size/count, line count, word count?

    template_filename = 'main.html'
    template_string = get_template(template_filename)

    result = []
    # DOCTYPE and html lang="en" - break the 50% screen height in the textarea, only works with plain old html tag
    #result.append('<!DOCTYPE html>')
    #result.append('<html lang="en">')

    if isinstance(xerox, FakeXerox):
        # TODO make pretty/styled
        clipboard_missing_warning = """<br /><b>Native clipboard support missing</b>, install xerox (or Android support lib), using non-persistent/temporary memory.
        <br />
    """

    # import pdb ; pdb.set_trace()
    print('DEBUG path_info %r pre start_response' % path_info) ; sys.stdout.flush()
    start_response(status, response_headers)
    print('DEBUG path_info %r pre return' % path_info) ; sys.stdout.flush()

    # super limited mustache, simple value replacement - NOTE no escaping.
    result = template_string.replace('{{character_count_str}}', escape(character_count_str))
    result = result.replace('{{clipboard_contents}}', escape(clipboard_contents))
    result = result.replace('{{{clipboard_missing_warning}}}', clipboard_missing_warning)

    return [result.encode('utf-8')]


def doit(filename=None):
    hostname = '0.0.0.0'  # allow any client
    # hostname = 'localhost'  # limit to local only
    port = int(os.environ.get('PORT', 8000))

    if filename:
        print('Using file %s as initial clipboard contents' % (filename, ))
        f = open(filename, 'r')  # assume locale encoding...
        clipboard_copy(f.read())
        f.close()

    print('Attempting to listen on http://%s:%d' % (hostname, port))
    print('Issue CTRL-C (Windows CTRL-Break instead) to stop')

    ip_addr = find_ip()
    print("http://%s:%s/" % ('localhost', port))
    url_str = "http://%s:%s/" % (ip_addr, port)
    print(url_str)
    # display_console_qrcode = webbrowser = None  # Quick disable launch browser and QRcode
    qrcode_url = gen_qrcode_url(url_str)
    print(qrcode_url)
    if display_console_qrcode:
        display_console_qrcode(url_str)
    else:
        print('console qrcode support missing, install segno or pyqrcodeng')
    if isinstance(xerox, FakeXerox):
        print('clipboard support missing, install xerox (or Android support lib)')
    if webbrowser:
        webbrowser.open(qrcode_url)

    if anywsgi:
        anywsgi.my_start_server(application, listen_address=hostname, listen_port=port)
    else:
        httpd = make_server(hostname, port, application)
        httpd.serve_forever()


def main(argv=None):
    if argv is None:
        argv = sys.argv

    print('Python %s on %s' % (sys.version, sys.platform))
    print('Clipboard Confusion v%s' % __version__)
    try:
        filename = argv[1]
    except IndexError:
        filename = None
    doit(filename=filename)

    return 0


if __name__ == "__main__":
    sys.exit(main())
