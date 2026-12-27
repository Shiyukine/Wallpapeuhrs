"""Version checks, and the update manifest that Update.cs downloads.

usage:
  python build/update_manifest.py version [tag]
      Prints the version of the tag, or of Update.cs without a tag (1.2.3).
      The tag must be versionName, with or without a suffix (v1.2.3, v1.2.3-1, v1.2.3-test.1).
  python build/update_manifest.py write <tag> <notes file> <live manifest or ""> <output>
      Writes the manifest: "<versionNumber> [|] <versionName>", then the version notes.
      The tag must be exactly versionName, so a test tag never reaches the users.
"""
import os
import re
import sys

UPDATE_CS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Wallpapeuhrs", "Update.cs")
SEPARATOR = " [|] "


def read_version(source):
    name = re.search(r'\bversionName\s*=\s*"([^"]+)"', source)
    number = re.search(r"\bversionNumber\s*=\s*(\d+)", source)
    if not name or not number:
        raise ValueError("versionName or versionNumber not found in Update.cs")
    return name.group(1), int(number.group(1))


def check_tag(name, tag):
    if tag != name:
        raise ValueError("the tag is %s but versionName in Update.cs is %s" % (tag, name))


def tag_version(name, tag):
    if not re.fullmatch(re.escape(name) + r"(-[\w.]+)?", tag):
        check_tag(name, tag)
    return tag.lstrip("v")


def make_manifest(name, number, notes):
    notes = "\n".join(notes.splitlines()).strip()
    if not notes:
        raise ValueError("the release text is empty: write the version notes there")
    if SEPARATOR in notes:
        raise ValueError('the version notes cannot contain "%s": the app would cut them there' % SEPARATOR)
    if "<?" in notes:
        raise ValueError('the version notes cannot contain "<?": the server would run it as PHP')
    return "%d%s%s\n%s" % (number, SEPARATOR, name, notes)


def check_live(name, number, live):
    """The app only updates when the number goes up, so a forgotten one would reach nobody."""
    match = re.match(r"\s*(\d+) \[\|\] (\S+)", live)
    if not match:
        raise ValueError("cannot read the live manifest: %r" % live[:80])
    live_number, live_name = int(match.group(1)), match.group(2)
    if number < live_number:
        raise ValueError("%s (%d) is older than the live %s (%d)" % (name, number, live_name, live_number))
    if number == live_number and name != live_name:
        raise ValueError("versionNumber %d is already used by %s: raise it in Update.cs" % (number, live_name))


def read(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def write_manifest(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main(args):
    name, number = read_version(read(UPDATE_CS))
    if args[:1] == ["version"] and len(args) <= 2:
        print(tag_version(name, args[1] if len(args) == 2 else name))
    elif args[:1] == ["write"] and len(args) == 5:
        _, tag, notes, live, output = args
        check_tag(name, tag)
        if live:
            check_live(name, number, read(live))
        write_manifest(output, make_manifest(name, number, read(notes)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except ValueError as error:
        print("::error::%s" % error, file=sys.stderr)
        sys.exit(1)
