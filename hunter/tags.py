"""Unified tag read/write over mutagen for the formats a BEMANI collection uses."""
from __future__ import annotations

import base64
from pathlib import Path

import mutagen
from mutagen.apev2 import APEv2File
from mutagen.flac import FLAC, Picture
from mutagen.id3 import (APIC, COMM, ID3, TALB, TCOM, TCON, TDRC, TIT2, TPE1,
                         TPE2, TPOS, TPUB, TRCK, TXXX, ID3NoHeaderError)
from mutagen.mp4 import MP4, MP4Cover, MP4FreeForm

FIELDS = ["title", "artist", "album", "albumartist", "tracknumber", "discnumber",
          "date", "genre", "composer", "catalog", "label", "comment"]

AUDIO_EXT = {".flac", ".mp3", ".m4a", ".mp4", ".aac", ".ogg", ".oga", ".opus",
             ".wav", ".aif", ".aiff", ".ape", ".wv", ".wma", ".dsf", ".tta"}

_VORBIS = {
    "title": ["TITLE"], "artist": ["ARTIST"], "album": ["ALBUM"],
    "albumartist": ["ALBUMARTIST", "ALBUM ARTIST"], "tracknumber": ["TRACKNUMBER"],
    "discnumber": ["DISCNUMBER"], "date": ["DATE", "YEAR"], "genre": ["GENRE"],
    "composer": ["COMPOSER"], "catalog": ["CATALOGNUMBER", "CATALOG"],
    "label": ["LABEL", "ORGANIZATION", "PUBLISHER"], "comment": ["COMMENT", "DESCRIPTION"],
}
_APE = {
    "title": ["Title"], "artist": ["Artist"], "album": ["Album"],
    "albumartist": ["Album Artist", "AlbumArtist"], "tracknumber": ["Track"],
    "discnumber": ["Disc"], "date": ["Year"], "genre": ["Genre"], "composer": ["Composer"],
    "catalog": ["CATALOGNUMBER", "Catalog"], "label": ["Label", "Publisher"],
    "comment": ["Comment"],
}
_ID3 = {"title": "TIT2", "artist": "TPE1", "album": "TALB", "albumartist": "TPE2",
        "tracknumber": "TRCK", "discnumber": "TPOS", "date": "TDRC", "genre": "TCON",
        "composer": "TCOM", "label": "TPUB"}
_ID3_CLS = {"TIT2": TIT2, "TPE1": TPE1, "TALB": TALB, "TPE2": TPE2, "TRCK": TRCK,
            "TPOS": TPOS, "TDRC": TDRC, "TCON": TCON, "TCOM": TCOM, "TPUB": TPUB}
_MP4 = {"title": "\xa9nam", "artist": "\xa9ART", "album": "\xa9alb", "albumartist": "aART",
        "date": "\xa9day", "genre": "\xa9gen", "composer": "\xa9wrt", "comment": "\xa9cmt"}
_MP4_FF = {"catalog": "----:com.apple.iTunes:CATALOGNUMBER",
           "label": "----:com.apple.iTunes:LABEL"}


def _kind(audio) -> str:
    if isinstance(audio, FLAC):
        return "flac"
    if isinstance(audio, MP4):
        return "mp4"
    if isinstance(audio, APEv2File) or type(audio).__name__ in ("MonkeysAudio", "WavPack", "TrueAudio") and not isinstance(getattr(audio, "tags", None), ID3):
        return "ape"
    tags = getattr(audio, "tags", None)
    if isinstance(tags, ID3) or type(audio).__name__ in ("MP3", "WAVE", "AIFF", "DSF", "EasyMP3"):
        return "id3"
    if tags is not None and hasattr(tags, "vendor"):
        return "vorbis"
    if type(audio).__name__ == "ASF":
        return "asf"
    return "other"


def _s(v) -> str:
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        v = [x for x in v if x not in (None, "")]
        return "; ".join(_s(x) for x in v)
    if isinstance(v, bytes):
        try:
            return v.decode("utf-8")
        except UnicodeDecodeError:
            return v.decode("latin-1", "replace")
    return str(v)


def open_audio(path: str | Path):
    return mutagen.File(str(path))


def read_tags(path: str | Path) -> dict:
    """Return {'fields': {...}, 'info': {...}, 'has_cover': bool, 'kind': str}."""
    out = {f: "" for f in FIELDS}
    info: dict = {}
    has_cover = False
    kind = "other"
    try:
        audio = open_audio(path)
    except Exception as e:  # corrupt file
        return {"fields": out, "info": {"error": str(e)}, "has_cover": False, "kind": "error"}
    if audio is None:
        return {"fields": out, "info": {}, "has_cover": False, "kind": "unknown"}
    kind = _kind(audio)
    i = getattr(audio, "info", None)
    if i is not None:
        info["length"] = round(float(getattr(i, "length", 0) or 0), 2)
        br = getattr(i, "bitrate", 0) or 0
        info["bitrate"] = int(br / 1000) if br else 0
        info["sample_rate"] = getattr(i, "sample_rate", 0) or 0
        info["bits"] = getattr(i, "bits_per_sample", 0) or 0
        info["channels"] = getattr(i, "channels", 0) or 0
    tags = audio.tags
    try:
        if kind in ("flac", "vorbis"):
            if tags is not None:
                low = {k.upper(): v for k, v in tags.items()} if hasattr(tags, "items") else {}
                for f, keys in _VORBIS.items():
                    for k in keys:
                        if k in low and low[k]:
                            out[f] = _s(low[k]); break
                has_cover = bool(getattr(audio, "pictures", None)) or "METADATA_BLOCK_PICTURE" in low
        elif kind == "id3":
            if tags is not None:
                for f, fid in _ID3.items():
                    fr = tags.get(fid)
                    if fr is not None:
                        out[f] = _s([str(t) for t in fr.text]) if hasattr(fr, "text") else _s(fr)
                for fr in tags.getall("TXXX"):
                    d = (fr.desc or "").upper()
                    if d in ("CATALOGNUMBER", "CATALOG", "CATALOG NUMBER") and not out["catalog"]:
                        out["catalog"] = _s(fr.text)
                    elif d in ("LABEL",) and not out["label"]:
                        out["label"] = _s(fr.text)
                comms = tags.getall("COMM")
                if comms:
                    pref = [c for c in comms if not c.desc] or comms
                    out["comment"] = _s(pref[0].text)
                has_cover = bool(tags.getall("APIC"))
        elif kind == "mp4":
            if tags is not None:
                for f, k in _MP4.items():
                    if k in tags:
                        out[f] = _s(tags[k])
                for f, k in _MP4_FF.items():
                    if k in tags:
                        out[f] = _s([bytes(x) for x in tags[k]])
                if "trkn" in tags and tags["trkn"]:
                    n, t = (list(tags["trkn"][0]) + [0, 0])[:2]
                    out["tracknumber"] = f"{n}/{t}" if t else str(n)
                if "disk" in tags and tags["disk"]:
                    n, t = (list(tags["disk"][0]) + [0, 0])[:2]
                    out["discnumber"] = f"{n}/{t}" if t else str(n)
                has_cover = bool(tags.get("covr"))
        elif kind == "ape":
            if tags is not None:
                low = {k.lower(): v for k, v in tags.items()}
                for f, keys in _APE.items():
                    for k in keys:
                        if k.lower() in low:
                            out[f] = _s(str(low[k.lower()])); break
                has_cover = "cover art (front)" in low
        elif kind == "asf":
            if tags is not None:
                m = {"title": "Title", "artist": "Author", "album": "WM/AlbumTitle",
                     "albumartist": "WM/AlbumArtist", "tracknumber": "WM/TrackNumber",
                     "discnumber": "WM/PartOfSet", "date": "WM/Year", "genre": "WM/Genre",
                     "composer": "WM/Composer", "label": "WM/Publisher"}
                for f, k in m.items():
                    if k in tags:
                        out[f] = _s([str(x) for x in tags[k]])
                has_cover = "WM/Picture" in tags
    except Exception as e:
        info["error"] = f"tag read: {e}"
    return {"fields": out, "info": info, "has_cover": has_cover, "kind": kind}


def writable(kind: str) -> bool:
    return kind in ("flac", "vorbis", "id3", "mp4", "ape")


def read_embedded_cover(path: str | Path) -> tuple[bytes, str] | None:
    try:
        audio = open_audio(path)
    except Exception:
        return None
    if audio is None:
        return None
    kind = _kind(audio)
    tags = audio.tags
    try:
        if kind == "flac" and audio.pictures:
            pics = sorted(audio.pictures, key=lambda p: 0 if p.type == 3 else 1)
            return pics[0].data, pics[0].mime or "image/jpeg"
        if kind == "vorbis" and tags is not None:
            for b64 in tags.get("metadata_block_picture", []) or []:
                p = Picture(base64.b64decode(b64))
                return p.data, p.mime or "image/jpeg"
        if kind == "id3" and tags is not None:
            apics = tags.getall("APIC")
            if apics:
                apics.sort(key=lambda a: 0 if a.type == 3 else 1)
                return apics[0].data, apics[0].mime or "image/jpeg"
        if kind == "mp4" and tags is not None and tags.get("covr"):
            c = tags["covr"][0]
            return bytes(c), "image/png" if c.imageformat == MP4Cover.FORMAT_PNG else "image/jpeg"
        if kind == "ape" and tags is not None:
            for k, v in tags.items():
                if k.lower() == "cover art (front)":
                    data = bytes(v.value)
                    i = data.find(b"\x00")
                    return data[i + 1:], "image/jpeg"
    except Exception:
        return None
    return None


def _id3_set(tags: ID3, field: str, value: str) -> None:
    if field in _ID3:
        fid = _ID3[field]
        tags.delall(fid)
        if value:
            tags.add(_ID3_CLS[fid](encoding=3, text=[value]))
    elif field in ("catalog", "label"):
        desc = "CATALOGNUMBER" if field == "catalog" else "LABEL"
        for fr in list(tags.getall("TXXX")):
            if (fr.desc or "").upper() == desc:
                tags.delall(f"TXXX:{fr.desc}")
        if value:
            tags.add(TXXX(encoding=3, desc=desc, text=[value]))
    elif field == "comment":
        for fr in list(tags.getall("COMM")):
            if not fr.desc:
                tags.delall(f"COMM::{fr.lang}")
        if value:
            tags.add(COMM(encoding=3, lang="eng", desc="", text=[value]))


def _mp4_pair(value: str) -> tuple[int, int]:
    parts = str(value).split("/")
    try:
        n = int(parts[0].strip() or 0)
    except ValueError:
        n = 0
    try:
        t = int(parts[1].strip()) if len(parts) > 1 else 0
    except ValueError:
        t = 0
    return n, t


def write_tags(path: str | Path, fields: dict, cover: tuple[bytes, str] | None = None) -> None:
    """Write the given fields ('' clears a field). Optional cover replaces front cover."""
    audio = open_audio(path)
    if audio is None:
        raise ValueError("Unsupported file")
    kind = _kind(audio)
    if not writable(kind):
        raise ValueError(f"Writing tags to {Path(path).suffix} is not supported")

    if kind in ("flac", "vorbis"):
        if audio.tags is None:
            audio.add_tags()
        tags = audio.tags
        for f, v in fields.items():
            if f not in _VORBIS:
                continue
            keys = _VORBIS[f]
            for k in keys:
                for existing in [x for x in list(tags.keys()) if x.upper() == k]:
                    del tags[existing]
            if v:
                tags[keys[0]] = [v]
        if cover:
            pic = Picture()
            pic.type = 3
            pic.mime = cover[1]
            pic.desc = "Front Cover"
            pic.data = cover[0]
            if kind == "flac":
                audio.clear_pictures()
                audio.add_picture(pic)
            else:
                tags["METADATA_BLOCK_PICTURE"] = [base64.b64encode(pic.write()).decode("ascii")]
        audio.save()
        return

    if kind == "id3":
        if audio.tags is None:
            try:
                audio.add_tags()
            except Exception:
                pass
        tags = audio.tags
        if tags is None:
            try:
                tags = ID3(str(path))
            except ID3NoHeaderError:
                tags = ID3()
        for f, v in fields.items():
            _id3_set(tags, f, v)
        if cover:
            tags.delall("APIC")
            tags.add(APIC(encoding=3, mime=cover[1], type=3, desc="Front Cover", data=cover[0]))
        if tags is audio.tags:
            audio.save(v2_version=3) if type(audio).__name__ == "MP3" else audio.save()
        else:
            tags.save(str(path), v2_version=3)
        return

    if kind == "mp4":
        if audio.tags is None:
            audio.add_tags()
        tags = audio.tags
        for f, v in fields.items():
            if f in _MP4:
                if v:
                    tags[_MP4[f]] = [v]
                else:
                    tags.pop(_MP4[f], None)
            elif f in _MP4_FF:
                if v:
                    tags[_MP4_FF[f]] = [MP4FreeForm(v.encode("utf-8"))]
                else:
                    tags.pop(_MP4_FF[f], None)
            elif f == "tracknumber":
                if v:
                    tags["trkn"] = [_mp4_pair(v)]
                else:
                    tags.pop("trkn", None)
            elif f == "discnumber":
                if v:
                    tags["disk"] = [_mp4_pair(v)]
                else:
                    tags.pop("disk", None)
        if cover:
            fmt = MP4Cover.FORMAT_PNG if cover[1] == "image/png" else MP4Cover.FORMAT_JPEG
            tags["covr"] = [MP4Cover(cover[0], imageformat=fmt)]
        audio.save()
        return

    if kind == "ape":
        if audio.tags is None:
            audio.add_tags()
        tags = audio.tags
        for f, v in fields.items():
            if f not in _APE:
                continue
            for k in _APE[f]:
                for existing in [x for x in list(tags.keys()) if x.lower() == k.lower()]:
                    del tags[existing]
            if v:
                tags[_APE[f][0]] = v
        if cover:
            from mutagen.apev2 import BINARY, APEValue
            tags["Cover Art (Front)"] = APEValue(b"cover.jpg\x00" + cover[0], BINARY)
        audio.save()
        return
