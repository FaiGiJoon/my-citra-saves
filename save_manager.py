#!/usr/bin/env python3
"""
Universal Save Manager CLI

A tool for managing, validating, searching, adding, importing, and exporting
game save files across multiple gaming platforms and emulators.
"""

import argparse
import datetime
import hashlib
import json
import os
import shutil
import sys

DEFAULT_DB_PATH = "database.json"

PLATFORM_EMULATOR_MAP = {
    "3ds": ["Citra", "Lime3DS", "Azahar", "Panda3DS", "C3DS"],
    "switch": ["Yuzu", "Ryujinx", "Suyu", "Sudachi"],
    "nds": ["DeSmuME", "melonDS", "NO$GBA"],
    "gba": ["mGBA", "VBA-M", "RetroArch (mgba)"],
    "snes": ["Snes9x", "bsnes", "RetroArch (snes9x)"],
    "nes": ["Mesen", "FCEUX", "RetroArch (nestopia)"],
    "n64": ["Project64", "Mupen64Plus", "RetroArch (mupen64plus)"],
    "gamecube": ["Dolphin"],
    "wii": ["Dolphin"],
    "ps1": ["DuckStation", "PCSX-Reloaded", "RetroArch (beetle-psx)"],
    "ps2": ["PCSX2"],
    "psp": ["PPSSPP"],
    "pc": ["PC Native / Steam"],
}


def compute_checksums(filepath):
    """Compute SHA-256 and MD5 checksums for a file."""
    sha256 = hashlib.sha256()
    md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
            md5.update(chunk)
    return sha256.hexdigest(), md5.hexdigest()


def load_database(db_path=DEFAULT_DB_PATH):
    """Load and parse database.json."""
    if not os.path.exists(db_path):
        return {
            "version": "1.0.0",
            "name": "Universal Emulator Save Database",
            "description": "A universal database and index for game save files across multiple gaming platforms and emulators.",
            "entries": []
        }
    with open(db_path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_database(db, db_path=DEFAULT_DB_PATH):
    """Write database structure to JSON file."""
    with open(db_path, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)
        f.write("\n")


def cmd_list(args):
    """List or search save files in the database."""
    db = load_database(args.db)
    entries = db.get("entries", [])

    if args.platform:
        entries = [e for e in entries if e.get("platform_code", "").lower() == args.platform.lower() or args.platform.lower() in e.get("platform", "").lower()]
    if args.query:
        q = args.query.lower()
        entries = [
            e for e in entries
            if q in e.get("title", "").lower()
            or q in e.get("id", "").lower()
            or any(q in em.lower() for em in e.get("compatible_emulators", []))
        ]

    if not entries:
        print("No matching save entries found.")
        return

    print(f"Found {len(entries)} save file(s):\n")
    for entry in entries:
        emulators = ", ".join(entry.get("compatible_emulators", []))
        print(f"• [{entry.get('platform', 'Unknown')}] {entry.get('title', 'Untitled')} (ID: {entry.get('id', 'N/A')})")
        print(f"  Path: {entry.get('path')}")
        print(f"  Emulators: {emulators}")
        print(f"  SHA256: {entry.get('checksums', {}).get('sha256', 'N/A')}")
        print()


def cmd_info(args):
    """Show detailed info for a specific save entry by ID or Title."""
    db = load_database(args.db)
    entries = db.get("entries", [])
    target = None
    for entry in entries:
        if entry.get("id", "").lower() == args.identifier.lower() or entry.get("title", "").lower() == args.identifier.lower():
            target = entry
            break

    if not target:
        print(f"Error: Entry '{args.identifier}' not found in database.")
        sys.exit(1)

    print("=" * 60)
    print(f" Title:       {target.get('title')}")
    print(f" ID:          {target.get('id')}")
    print(f" Platform:    {target.get('platform')} ({target.get('platform_code')})")
    print(f" Region:      {target.get('region', 'N/A')}")
    print(f" File Path:   {target.get('path')}")
    print(f" File Size:   {target.get('file_size')} bytes")
    print(f" SHA-256:     {target.get('checksums', {}).get('sha256')}")
    print(f" MD5:         {target.get('checksums', {}).get('md5')}")
    print(f" Emulators:   {', '.join(target.get('compatible_emulators', []))}")
    print(f" Last Update: {target.get('updated_at')}")
    print(f" Notes:       {target.get('notes', 'None')}")
    print("=" * 60)


def cmd_validate(args):
    """Validate database schema and verify that save files exist with matching hashes."""
    db = load_database(args.db)
    entries = db.get("entries", [])
    print(f"Validating {len(entries)} database entry(ies)...\n")

    passed = 0
    failed = 0

    for entry in entries:
        title = entry.get("title", "Unknown")
        rel_path = entry.get("path")
        expected_sha = entry.get("checksums", {}).get("sha256")

        if not rel_path or not os.path.exists(rel_path):
            print(f"[FAIL] {title}: File missing at '{rel_path}'")
            failed += 1
            continue

        actual_sha, actual_md5 = compute_checksums(rel_path)
        actual_size = os.path.getsize(rel_path)

        if expected_sha and actual_sha != expected_sha:
            print(f"[FAIL] {title}: Checksum mismatch!")
            print(f"       Expected SHA-256: {expected_sha}")
            print(f"       Actual SHA-256:   {actual_sha}")
            failed += 1
            continue

        if entry.get("file_size") and actual_size != entry.get("file_size"):
            print(f"[FAIL] {title}: Size mismatch (expected {entry.get('file_size')}, got {actual_size})")
            failed += 1
            continue

        print(f"[OK]   {title} ({rel_path}) - Checksum & size verified.")
        passed += 1

    print(f"\nValidation finished: {passed} passed, {failed} failed.")
    if failed > 0:
        sys.exit(1)


def cmd_add(args):
    """Add or update a save file entry in database.json."""
    if not os.path.exists(args.file_path):
        print(f"Error: Save file '{args.file_path}' does not exist.")
        sys.exit(1)

    db = load_database(args.db)
    sha256, md5 = compute_checksums(args.file_path)
    file_size = os.path.getsize(args.file_path)
    file_name = os.path.basename(args.file_path)

    plat_code = args.platform_code.lower()
    default_emus = PLATFORM_EMULATOR_MAP.get(plat_code, [])
    emulators = [e.strip() for e in args.emulators.split(",")] if args.emulators else default_emus

    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    new_entry = {
        "id": args.id,
        "title": args.title,
        "platform": args.platform or plat_code.upper(),
        "platform_code": plat_code,
        "region": args.region or "Global",
        "path": args.file_path,
        "filename": file_name,
        "file_size": file_size,
        "checksums": {
            "sha256": sha256,
            "md5": md5
        },
        "compatible_emulators": emulators,
        "notes": args.notes or "",
        "updated_at": now_iso
    }

    # Check if ID already exists and update, or append new
    entries = db.get("entries", [])
    updated = False
    for i, entry in enumerate(entries):
        if entry.get("id") == args.id:
            entries[i] = new_entry
            updated = True
            break

    if not updated:
        entries.append(new_entry)

    db["entries"] = entries
    save_database(db, args.db)

    print(f"Successfully {'updated' if updated else 'added'} '{args.title}' (ID: {args.id}) in '{args.db}'.")


def cmd_export(args):
    """Export a save file from database to a target directory or file path."""
    db = load_database(args.db)
    entries = db.get("entries", [])
    target = None
    for entry in entries:
        if entry.get("id", "").lower() == args.identifier.lower() or entry.get("title", "").lower() == args.identifier.lower():
            target = entry
            break

    if not target:
        print(f"Error: Save entry '{args.identifier}' not found.")
        sys.exit(1)

    src_path = target.get("path")
    if not os.path.exists(src_path):
        print(f"Error: Source save file '{src_path}' missing.")
        sys.exit(1)

    dest_path = args.destination
    if os.path.isdir(dest_path):
        dest_path = os.path.join(dest_path, target.get("filename", os.path.basename(src_path)))

    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    shutil.copy2(src_path, dest_path)
    print(f"Successfully exported save '{target.get('title')}' to '{dest_path}'.")


def cmd_import(args):
    """Import an external save file to overwrite/update a save in the database."""
    if not os.path.exists(args.source):
        print(f"Error: Source file '{args.source}' does not exist.")
        sys.exit(1)

    db = load_database(args.db)
    entries = db.get("entries", [])
    target = None
    for entry in entries:
        if entry.get("id", "").lower() == args.identifier.lower() or entry.get("title", "").lower() == args.identifier.lower():
            target = entry
            break

    if not target:
        print(f"Error: Save entry '{args.identifier}' not found.")
        sys.exit(1)

    dest_path = target.get("path")
    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    shutil.copy2(args.source, dest_path)

    sha256, md5 = compute_checksums(dest_path)
    file_size = os.path.getsize(dest_path)
    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    target["checksums"]["sha256"] = sha256
    target["checksums"]["md5"] = md5
    target["file_size"] = file_size
    target["updated_at"] = now_iso

    save_database(db, args.db)
    print(f"Successfully imported save file '{args.source}' to '{dest_path}' and updated database entry.")


def main():
    parser = argparse.ArgumentParser(description="Universal Save Manager CLI")
    parser.add_argument("--db", default=DEFAULT_DB_PATH, help="Path to database.json manifest")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # list command
    p_list = subparsers.add_parser("list", help="List and search saves in database")
    p_list.add_argument("-p", "--platform", help="Filter by platform code (e.g. 3ds, gba, switch, ps1)")
    p_list.add_argument("-q", "--query", help="Search string for title, ID, or emulator name")
    p_list.set_defaults(func=cmd_list)

    # info command
    p_info = subparsers.add_parser("info", help="Display details for a save entry")
    p_info.add_argument("identifier", help="Game Title ID or Title name")
    p_info.set_defaults(func=cmd_info)

    # validate command
    p_val = subparsers.add_parser("validate", help="Validate database integrity and save files")
    p_val.set_defaults(func=cmd_validate)

    # add command
    p_add = subparsers.add_parser("add", help="Add or update a save entry in database")
    p_add.add_argument("--id", required=True, help="Title ID / Game ID (e.g., 0004000000055D00, SLUS-00001)")
    p_add.add_argument("--title", required=True, help="Game Title")
    p_add.add_argument("--file-path", required=True, help="Path to save file")
    p_add.add_argument("--platform-code", required=True, help="Platform short code (e.g., 3ds, gba, switch, snes, ps1, ps2, psp)")
    p_add.add_argument("--platform", help="Platform display name (e.g., Nintendo 3DS)")
    p_add.add_argument("--region", help="Game region (e.g., USA, EUR, JPN, Global)")
    p_add.add_argument("--emulators", help="Comma-separated list of compatible emulators")
    p_add.add_argument("--notes", help="Notes or compatibility details")
    p_add.set_defaults(func=cmd_add)

    # export command
    p_exp = subparsers.add_parser("export", help="Export save file to a destination path/dir")
    p_exp.add_argument("identifier", help="Game Title ID or Title name")
    p_exp.add_argument("destination", help="Target file path or directory")
    p_exp.set_defaults(func=cmd_export)

    # import command
    p_imp = subparsers.add_parser("import", help="Import an external save file into the database")
    p_imp.add_argument("identifier", help="Game Title ID or Title name")
    p_imp.add_argument("source", help="Source save file path")
    p_imp.set_defaults(func=cmd_import)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
