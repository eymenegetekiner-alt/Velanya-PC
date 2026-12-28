# -*- coding: utf-8 -*-
"""OpenGL ES 2 bağlantısı (ctypes ile, ek paket gerekmez)."""
import ctypes
from ctypes import c_float as F, c_int as I, c_uint as U, c_void_p as P, c_char_p, c_ubyte, c_ssize_t, byref

_lib = None
for _n in ("libGLESv2.so", "libGLESv2.so.2"):
    try:
        _lib = ctypes.CDLL(_n)
        break
    except OSError:
        pass
if _lib is None:
    raise ImportError("libGLESv2 bulunamadı")

GL_TRIANGLES, GL_FLOAT, GL_BYTE, GL_UNSIGNED_BYTE = 4, 0x1406, 0x1400, 0x1401
GL_ARRAY_BUFFER, GL_STATIC_DRAW = 0x8892, 0x88E4
GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_COMPILE_STATUS, GL_LINK_STATUS = 0x8B31, 0x8B30, 0x8B81, 0x8B82
GL_TEXTURE_2D, GL_TEXTURE0, GL_TEXTURE1 = 0x0DE1, 0x84C0, 0x84C1
GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_TEXTURE_MAG_FILTER, GL_TEXTURE_MIN_FILTER = 0x2802, 0x2803, 0x2800, 0x2801
GL_LINEAR, GL_LINEAR_MIPMAP_LINEAR, GL_REPEAT, GL_CLAMP_TO_EDGE = 0x2601, 0x2703, 0x2901, 0x812F
GL_RGB, GL_RGBA = 0x1907, 0x1908
GL_UNPACK_ALIGNMENT, GL_PACK_ALIGNMENT = 0x0CF5, 0x0D05
GL_DEPTH_TEST, GL_BLEND, GL_POLYGON_OFFSET_FILL, GL_LEQUAL = 0x0B71, 0x0BE2, 0x8037, 0x0203
GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA = 0x0302, 0x0303
GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT = 0x4000, 0x0100
GL_FRAMEBUFFER, GL_RENDERBUFFER, GL_COLOR_ATTACHMENT0, GL_DEPTH_ATTACHMENT = 0x8D40, 0x8D41, 0x8CE0, 0x8D00
GL_FRAMEBUFFER_COMPLETE, GL_DEPTH_COMPONENT16, GL_DEPTH_COMPONENT24 = 0x8CD5, 0x81A5, 0x81A6
GL_EXTENSIONS, GL_RENDERER = 0x1F03, 0x1F01


def _f(name, res, *args):
    f = getattr(_lib, name)
    f.restype, f.argtypes = res, list(args)
    globals()[name] = f


for _n, _r, *_a in (
        ("glCreateProgram", U), ("glCreateShader", U, U), ("glCompileShader", None, U), ("glAttachShader", None, U, U),
        ("glLinkProgram", None, U), ("glUseProgram", None, U), ("glBindAttribLocation", None, U, U, c_char_p),
        ("glBindBuffer", None, U, U), ("glBindTexture", None, U, U), ("glActiveTexture", None, U), ("glPixelStorei", None, U, I),
        ("glTexParameteri", None, U, U, I), ("glTexParameterf", None, U, U, F), ("glGenerateMipmap", None, U),
        ("glUniform1i", None, I, I), ("glUniform1f", None, I, F), ("glUniform2f", None, I, F, F), ("glUniform3f", None, I, F, F, F),
        ("glUniform4f", None, I, F, F, F, F), ("glUniform3fv", None, I, I, P), ("glUniformMatrix4fv", None, I, I, c_ubyte, P),
        ("glVertexAttribPointer", None, U, I, U, c_ubyte, I, P), ("glEnableVertexAttribArray", None, U),
        ("glDrawArrays", None, U, I, I), ("glEnable", None, U), ("glDisable", None, U), ("glDepthMask", None, c_ubyte),
        ("glDepthFunc", None, U), ("glBlendFunc", None, U, U), ("glPolygonOffset", None, F, F), ("glClearColor", None, F, F, F, F),
        ("glClear", None, U), ("glViewport", None, I, I, I, I), ("glBindFramebuffer", None, U, U), ("glBindRenderbuffer", None, U, U),
        ("glRenderbufferStorage", None, U, U, I, I), ("glFramebufferTexture2D", None, U, U, U, U, I),
        ("glFramebufferRenderbuffer", None, U, U, U, U), ("glCheckFramebufferStatus", U, U), ("glGetError", U)):
    _f(_n, _r, *_a)
_lib.glGetString.restype = c_char_p
_lib.glBufferData.argtypes = [U, c_ssize_t, P, U]
_lib.glTexImage2D.argtypes = [U, I, I, I, I, I, U, U, P]
_lib.glTexSubImage2D.argtypes = [U, I, I, I, I, I, U, U, P]
_lib.glReadPixels.argtypes = [I, I, I, I, U, U, P]
glBufferData = _lib.glBufferData
glTexSubImage2D = _lib.glTexSubImage2D


def glTexImage2D(t, lv, inner, w, h, b, fmt, typ, data):
    _lib.glTexImage2D(t, lv, inner, w, h, b, fmt, typ, data)


def glGetString(n):
    return (_lib.glGetString(n) or b"").decode("latin-1")


def _gen(name):
    v = U()
    getattr(_lib, name)(1, byref(v))
    return v.value


def _del(name, ids):
    for i in ids:
        getattr(_lib, name)(1, byref(U(i)))


glGenBuffers = lambda n: _gen("glGenBuffers")
glGenTextures = lambda n: _gen("glGenTextures")
glGenFramebuffers = lambda n: _gen("glGenFramebuffers")
glGenRenderbuffers = lambda n: _gen("glGenRenderbuffers")
glDeleteBuffers = lambda n, ids: _del("glDeleteBuffers", ids)


def glDeleteTextures(ids):
    _del("glDeleteTextures", ids)


def glDeleteFramebuffers(ids):
    _del("glDeleteFramebuffers", ids)


def glDeleteRenderbuffers(ids):
    _del("glDeleteRenderbuffers", ids)


def glShaderSource(s, src):
    b = c_char_p(src.encode("utf-8"))
    _lib.glShaderSource(U(s), 1, byref(b), None)


def _iv(name, o, k):
    v = I()
    getattr(_lib, name)(U(o), U(k), byref(v))
    return v.value


glGetShaderiv = lambda s, k: _iv("glGetShaderiv", s, k)
glGetProgramiv = lambda s, k: _iv("glGetProgramiv", s, k)


def _log(name, o):
    b = ctypes.create_string_buffer(4096)
    getattr(_lib, name)(U(o), 4095, None, b)
    return b.value.decode("utf-8", "replace")


glGetShaderInfoLog = lambda s: _log("glGetShaderInfoLog", s)
glGetProgramInfoLog = lambda s: _log("glGetProgramInfoLog", s)


def glGetUniformLocation(p, n):
    return _lib.glGetUniformLocation(U(p), c_char_p(n.encode()))


def read_rgba(x, y, w, h):
    b = ctypes.create_string_buffer(w * h * 4)
    _lib.glReadPixels(x, y, w, h, GL_RGBA, GL_UNSIGNED_BYTE, b)
    return b.raw
