# lightcraft — lightcraft-cli 0.8.0

Generated 2026-10-16 from the installed CLI. Regenerate: `scripts/gen_reference.sh`.

## Command line (`lightcraft-cli --help`)

```
lightcraft-cli — headless LightCraft (photo library + raw developer)

USAGE:
  lightcraft-cli run [OPTIONS] COMMAND [key=value | '{json}']… [COMMAND …]…
      Run one or more commands (ids from `commands`, or control-protocol methods such as
      engine.commands / ui.inspect / ui.screenshot) and print one JSON line per command:
      {"command", "ok", "result" | "error", "ms"}. A word without `=` starts the next
      command; values are JSON when they parse (1, true, [1,2], {…}), else strings. Exit status
      is non-zero when a command fails. Example:
        lightcraft-cli run --import ~/Photos/a.jpg develop.set control=light.exposure value=0.7 \
            develop.auto app.export path=/tmp/a.jpg longEdge=1600
      Options:
        --demo            headless, the procedural demo library
        --library DIR     headless, open (or create) a LightCraft library; edits are saved
        --import PATH     headless, import a file or folder first (repeatable)
        --connect [ADDR]  drive the running app (`lightcraft --control 7980`; default 127.0.0.1:7980)
        --script FILE|-   also run JSON lines {"command": id, "params": {…}} (or {"method": …})
        --keep-going      continue after a failed command
  lightcraft-cli mcp [OPTIONS] [FILES/FOLDERS…]
      MCP server (JSON-RPC 2.0 over stdio). Headless by default: an in-process session with the
      given files imported. Options:
        --connect [ADDR]  drive a running app instead (`lightcraft --control 7980`; default 127.0.0.1:7980)
        --demo            headless: start with the procedurally generated demo library
        --library DIR     headless: open (or create) a persistent LightCraft library; edits are saved
        --compact         list only the helper tools (every command stays reachable via run_command)
  lightcraft-cli render <IN> -o <OUT> [OPTIONS]
      Develop one file and export it (.jpg, .png, .tif, .webp, .avif, .jxl, .psd or .dng by extension) with the
      same encoder as the app's Export dialog. Options:
        --set CONTROL=VALUE  set a develop slider, repeatable (e.g. --set light.exposure=0.5)
        --settings FILE      merge a partial develop-settings JSON file
        --preset ID          apply a preset (see `commands`/presets.list)
        --size N             long edge in pixels (default: full size, cropped)
        --quality Q          JPEG/AVIF/JPEG XL quality 1..100 (default 92)
        --opt KEY=VALUE      any export option of `app.export`, repeatable (VALUE is JSON or a
                             string), e.g. --opt colorSpace=displayP3 --opt bitDepth=16
                             --opt percent=50 --opt shortEdge=1080 --opt ppi=300
                             --opt format=original (copy + XMP sidecar) --opt metadata=none
                             --opt addToPhotos=true --opt photosAlbum=NAME (macOS: then add
                             the file to Apple Photos, into that album)
  lightcraft-cli snapshot [OPTIONS] [FILES/FOLDERS…]
      Run the full app UI headlessly (no window, no GPU: CPU-rasterized egui) and write PNGs.
      Options:
        --demo            the procedural demo library (default unless --library or FILES)
        --library DIR     open (or create) a LightCraft library
        --script FILE     JSON-lines control-protocol requests (docs/control-protocol.md), one
                          per line: {"method": "ui.set", "params": {"view": "detail"}}.
                          Replies go to stdout. `ui.screenshot` without a path writes -o (then
                          OUT-2.png, OUT-3.png…); `ui.settle {timeoutMs?}` waits for renders.
                          A failed request ("ok": false) does not stop the script, but the exit
                          status is non-zero when any request failed.
        -o, --output OUT  PNG path (a final screenshot is written here if the script took none)
        --size WxH        window size in points (default 1600x1000)
        --scale S         pixels per point (default 1)
  lightcraft-cli merge hdr|panorama|hdr-panorama [OPTIONS] FILES…
      Photo Merge: writes <first>-HDR.dng / -Pano.dng / -HDR-Pano.dng next to the first file and
      prints the result as JSON. Options:
        --deghost none|low|medium|high   --no-align   --bracket N (HDR panorama)
        --projection auto|spherical|cylindrical|perspective   --boundary-warp 0..100
        --auto-crop   --fill-edges   --no-auto-settings
        --preview OUT.png   only render a ≤ 1024 px preview (nothing written next to the files)
  lightcraft-cli synth-merge hdr|panorama -o DIR
      Write synthetic merge inputs (procedural scene; bracketed DNGs or overlapping PNG views).
  lightcraft-cli denoise-serve [OPTIONS]
      Run AI Denoise tiles for LightCraft on other computers (LIGHTCRAFT_DENOISE_URL=<this host>:7990 and
      LIGHTCRAFT_DENOISE_TOKEN there; see docs/denoise.md). Serves the installed model selected in Settings,
      on this computer's graphics card when it can run it, else the CPU. Plain TCP: listen on a VPN/LAN
      address (e.g. the Tailscale IP) or firewall the port to it. Options:
        --model ID        an installed model other than the selected one
        --models DIR      the models folder (default: LIGHTCRAFT_DENOISE_MODELS, else this user's)
        --listen ADDR     address:port to listen on (default 127.0.0.1:7990)
        --token-env VAR   environment variable holding the shared token, ≥ 16 characters
                          (default LIGHTCRAFT_DENOISE_TOKEN)
        --run-on WHERE    auto (default), gpu or cpu
        --max-connections N   concurrent clients (default 8)
  lightcraft-cli commands [--json]   list every command id with its parameters
  lightcraft-cli controls [--json]   list every develop control id with its range
  lightcraft-cli calibrate [--max N] [--out DIR] FOLDERS/FILES…
      Fit a colour profile per camera model from raw files and their embedded camera JPEGs
      (Sony ARW, Nikon NEF, Fujifilm RAF): up to N files spread over the folders (default 300; 0 = all), pooled per
      model, written as <model>.json to DIR (default: the profiles folder LightCraft reads,
      <config>/camera-profiles, or $LIGHTCRAFT_CAMERA_PROFILES). Raws of a profiled model then
      take their colour from the profile and only their tone from their own JPEG.
  lightcraft-cli --version | --help
```

## MCP tools (`craft_mcp.py tools lightcraft`)

- command_list(enabled_only, filter): Every command (engine + UI when connected) with id, label, menu, shortcut, parameter doc and whether it is enabled now. Each id is also callable as tool `cmd_<i
- command_run(id, params): Run any LightCraft command by id with JSON params (see command_list for ids and parameter docs), e.g. {id: "photo.rate", params: {rating: 4}}.
- command_batch(steps, stop_on_error): Run several commands in order: {steps: [{id, params?}], stop_on_error?: true}. Returns {completed, failed, results: [{ok, result | error}]}.
- doc_inspect(): The library as JSON: current source, filter, sort, selection, active photo and undo/redo labels (library.state) plus counts (catalog.stats).
- render_preview(format, id, max_side): Render a photo with its current develop settings (cropped) and return it as an image (`max_side` is the long edge; does not change selection or save a file).
- list_commands(filter): Every command (engine + UI when connected) with id, label, menu, shortcut, parameter doc and whether it is enabled now. Each id is also callable as tool `cmd_<i
- run_command(command, params): Run any LightCraft command by id with JSON params (see list_commands for ids and parameter docs), e.g. {command: "photo.rate", params: {rating: 4}}.
- import(album, destination, mode, onDeleted, organize, paths, rename): Add image/raw files to the library. Folders are scanned recursively for photos; relative paths resolve against the server's working directory. The first importe
- query_photos(filter, limit, offset, sort): List photos (id, file name, size, rating, flag, edited…). Without filter/sort: the current library view.
- select_photos(active, ids, mode): Set the selection; the active photo (the one develop tools edit) is `active` or the first id.
- list_controls(section): Every develop slider (id like `light.exposure`, label, section, min, max, default, current value) for the active photo.
- get_develop(id): The full develop settings JSON of a photo (white balance, light, color, curves, mixer, grading, effects, crop, masks, spots…).
- set_develop(id, label, settings, values): Edit a photo (one undo step each for values and settings). `values` sets sliders by control id (see list_controls), e.g. {"light.exposure": 0.7, "light.contrast
- apply_preset(amount, ids, preset): Apply a develop preset (ids from cmd_presets_list) to the selection or `ids`, at `amount` percent (0..200, default 100).
- crop(angle, id, rect, reset): Set the crop of the active photo: `rect` [x0,y0,x1,y1] in normalized coordinates (0..1, origin top-left) of the straightened frame, `angle` in degrees. `reset: 
- render_photo(format, id, path, size): Render a photo with its current develop settings (cropped) and return it as an image so you can look at the result.
- export(addToPhotos, background, bitDepth, colorSpace, conflict, dir, dngCompression, dontEnlarge, format, hdr, hdrTransfer, height, id, ids, jxlEffort, jxlLossless, jxlProgressive, limitKb, longEdge, megapixels, metadata, naming, path, percent, photosAlbum, ppi, preset, quality, removeLocation, resize, sharpen, sharpenAmount, shortEdge, startNumber, subfolder, tiffCompression, watermark, width): Render and write photos. Give `path` (one photo; format from the extension unless `format` is set) or `dir` (batch, file names from `naming`).
- cmd_edit_undo(): Undo (command `edit.undo`). Params: {}. Menu: Edit. Shortcut: Cmd+Z.
- cmd_edit_redo(): Redo (command `edit.redo`). Params: {}. Menu: Edit. Shortcut: Cmd+Shift+Z.
- cmd_library_source(): Show Source (command `library.source`). Params: {kind: all|recentlyAdded|album|recentlyDeleted|picks|missing|libraryFolder, id?: albumId, path?: a path from lib
- cmd_library_filter(): Filter (command `library.filter`). Params: partial Filter: {text?, rating?, ratingOp?: atLeast|exactly|atMost, flag?: pick|reject|none|null, label?, kind?, merg
- cmd_library_folders(): Library Folders (command `library.folders`). Params: {} → [{name, path, count, own, volume, selectable, label?, children}] the disks and the folders the library
- cmd_library_removeFolder(): Remove Folder from Library (command `library.removeFolder`). Params: {path, disk?: bool} — move the library photos imported from this folder (and the folders in
- cmd_folder_label(): Set Folder Color Label (command `folder.label`). Params: {path, label: red|yellow|green|blue|purple|none} — give a folder of the library (one its photos were im
- cmd_library_clearFilter(): Clear Filters (command `library.clearFilter`). Params: {}. Menu: View.
- cmd_library_sort(): Sort (command `library.sort`). Params: {key?: captureDate|importDate|editDate|fileName|rating|fileSize|random, ascending?: bool, group?: auto|none|day|month|yea
- cmd_library_shuffle(): Reshuffle (command `library.shuffle`). Params: {seed?: 0..2^53-1} — sort at random; without `seed` a new shuffle each time. Menu: View › Sort.
- cmd_library_groups(): Date Groups (command `library.groups`). Params: {by?: day|month|year (default: the sort's grouping; auto = day)} → [{key, label, start, count}] date headers of 
- cmd_library_select(): Select Photos (command `library.select`). Params: {ids: [id], active?: id, mode?: replace|add|toggle|range} — every id must be a photo of the library.
- cmd_library_selectAll(): Select All (command `library.selectAll`). Params: {}. Menu: Edit. Shortcut: Cmd+A.
- cmd_library_devices(): Cameras and Cards (command `library.devices`). Params: {} → [{name, path (its DCIM folder), root}] — mounted volumes with a DCIM folder.
- cmd_photo_copyMetadata(): Copy Metadata (command `photo.copyMetadata`). Params: {} — title, caption, copyright (notice, status, usage terms, info URL), creator, location and keywords of 
- cmd_photo_pasteMetadata(): Paste Metadata (command `photo.pasteMetadata`). Params: {ids?, fields?: [title|caption|copyright|copyrightStatus|usageTerms|copyrightUrl|creator|location|keywor
- cmd_library_selectBy(): Select by Flag, Rating or Label (command `library.selectBy`). Params: {flag?: pick|reject|none, rating?: 0..5, ratingOp?: gte|eq|lte (default gte), label?: red|
- cmd_library_selectNone(): Deselect All (command `library.selectNone`). Params: {}. Menu: Edit. Shortcut: Cmd+Shift+A.
- cmd_library_next(): Next Photo (command `library.next`). Params: {}. Shortcut: Right.
- cmd_library_previous(): Previous Photo (command `library.previous`). Params: {}. Shortcut: Left.
- cmd_library_down(): Photo Below (command `library.down`). Params: {rows?: n (photos to move forward; default 1, the grid passes the distance to the cell below)}. Shortcut: Down.
- cmd_library_up(): Photo Above (command `library.up`). Params: {rows?: n (photos to move back; default 1, the grid passes the distance to the cell above)}. Shortcut: Up.
- cmd_photo_rate(): Set Rating (command `photo.rate`). Params: {rating: 0..5, ids?, advance?: bool}. Menu: Photo › Set Rating.
- cmd_photo_decreaseRating(): Decrease Rating (command `photo.decreaseRating`). Params: {ids?, advance?: bool}.
- cmd_photo_increaseRating(): Increase Rating (command `photo.increaseRating`). Params: {ids?, advance?: bool}.
- cmd_photo_flag(): Set Flag (command `photo.flag`). Params: {flag: pick|reject|none, ids?, advance?: bool}. Menu: Photo › Set Flag.
- cmd_photo_pick(): Flag as Pick (command `photo.pick`). Params: {ids?}. Menu: Photo › Set Flag. Shortcut: P.
- cmd_photo_reject(): Flag as Reject (command `photo.reject`). Params: {ids?}. Menu: Photo › Set Flag. Shortcut: X.
- cmd_photo_unflag(): Unflag (command `photo.unflag`). Params: {ids?}. Menu: Photo › Set Flag. Shortcut: U.
- cmd_photo_label(): Set Color Label (command `photo.label`). Params: {label: red|yellow|green|blue|purple|none, ids?}. Menu: Photo › Set Color Label.
- cmd_photo_rotateLeft(): Rotate Left (command `photo.rotateLeft`). Params: {ids?}. Menu: Photo. Shortcut: Cmd+[.
- cmd_photo_rotateRight(): Rotate Right (command `photo.rotateRight`). Params: {ids?}. Menu: Photo. Shortcut: Cmd+].
- cmd_photo_flipHorizontal(): Flip Horizontal (command `photo.flipHorizontal`). Params: {ids?}. Menu: Photo.
- cmd_photo_flipVertical(): Flip Vertical (command `photo.flipVertical`). Params: {ids?}. Menu: Photo.
- cmd_photo_removeRegion(): Remove Face Box (command `photo.removeRegion`). Params: {id?, index} — remove one face / pet region (by its position in the photo's regions) from the photo in t
- cmd_photo_setRegion(): Resize Face Box (command `photo.setRegion`). Params: {id?, index, rect: {x0, y0, x1, y1}} — set one face / pet region's box (normalized, in the photo's upright 
- cmd_photo_delete(): Delete Photo (command `photo.delete`). Params: {ids?} — moves to Recently Deleted. Menu: Photo. Shortcut: Delete.
- cmd_photo_restore(): Restore (command `photo.restore`). Params: {ids?}. Menu: Photo.
- cmd_library_emptyRecentlyDeleted(): Empty Recently Deleted (command `library.emptyRecentlyDeleted`). Params: {} → {deleted} — removes every photo in Recently Deleted from the library (files on dis
- cmd_photo_deletePermanently(): Delete Permanently (command `photo.deletePermanently`). Params: {ids?}. Menu: Photo.
- cmd_photo_setMeta(): Edit Info (command `photo.setMeta`). Params: {ids?, title?, caption?, altText?, extendedDescription?, copyright?, copyrightStatus?: unknown|copyrighted|publicDo
- cmd_album_create(): New Album (command `album.create`). Params: {name, parent?: folderId, folder?: bool, addSelected?: bool} → {id, skipped} (skipped: Local photos of the selection
- cmd_album_createSmart(): New Smart Album… (command `album.createSmart`). Params: {name, rules?: partial Filter (rating, ratingOp, flag, label, kind, edited, keyword, camera, lens, dateF
- cmd_album_ruleFields(): Smart Album Rule Fields (command `album.ruleFields`). Params: {} → [{field, label, kind (text|keywords|number|date|choice|bool|album: an album id), group (field
- cmd_album_setRules(): Edit Smart Album (command `album.setRules`). Params: {id, rules?: partial Filter merged onto the current rules (null clears a field), replace?: bool, fromView?:
- cmd_album_rename(): Rename Album (command `album.rename`). Params: {id, name}.
- cmd_album_delete(): Delete Album (command `album.delete`). Params: {id} — deletes the album or folder and its descendants, keeping photos in the library; one undo step.
- cmd_album_move(): Move Album (command `album.move`). Params: {id, parent?: folderId|null}.
- cmd_album_reorder(): Reorder Album (command `album.reorder`). Params: {id, parent?: folderId|null, before?: albumId|null} — places the album (or folder) in `parent` (default: where 
- cmd_album_sort(): Sort Albums by Name (command `album.sort`). Params: {parent?: folderId|null} — drops the hand order of the albums inside the folder (default: the top level), so
- cmd_album_addPhotos(): Add to Album (command `album.addPhotos`). Params: {id: albumId, ids?: [photoIds]} (default: selection) → {added, skipped}; Local photos are skipped (albums hold
- cmd_album_toggleTarget(): Add to Target Album (command `album.toggleTarget`). Params: {ids?} — B: adds the photos to the target album (the Quick Collection unless one is set), or removes
- cmd_album_setTarget(): Set as Target Album (command `album.setTarget`). Params: {id: albumId | null} (null = the Quick Collection).
- cmd_album_clearQuick(): Clear Quick Collection (command `album.clearQuick`). Params: {}.
- cmd_library_autoImport(): Auto Import Settings (command `library.autoImport`). Params: {folder?: path | null (off), copy?: bool (copy into the library's Originals, else add in place), al
- cmd_library_autoImportScan(): Auto Import Now (command `library.autoImportScan`). Params: {listing?: [[path, size]] (the folder as listed by the caller, e.g. on a worker thread), start?: boo
- cmd_album_removePhotos(): Remove from Album (command `album.removePhotos`). Params: {id: albumId, ids?}.
- cmd_album_setCover(): Set as Album Cover (command `album.setCover`). Params: {id: albumId, photo?: photoId}.
- cmd_library_inspectLightroom(): Inspect Lightroom Catalog (command `library.inspectLightroom`). Params: {path: .lrcat} → {photos, collections, missing, warnings}; read-only, no Lightroom requi
- cmd_library_importLightroom(): Import Lightroom Catalog (command `library.importLightroom`). Params: {path: .lrcat, updateExisting?: false}; direct import of paths, ratings, flags, metadata, 
- cmd_library_importPreview(): Review Import (command `library.importPreview`). Params: {paths: [file or folder (recursive)]} → {candidates: [{path, name, format, kind, width, height, fileSiz
- cmd_library_import(): Import Photos (command `library.import`). Params: {paths: [file or folder (recursive)], mode?: add|copy|move (add = reference the files in place; copy = into th
- cmd_library_info(): Library Info (command `library.info`). Params: {}.
- cmd_library_compact(): Optimize Library (command `library.compact`). Params: {}. Menu: File.
- cmd_library_clearPreviews(): Clear Preview Cache (command `library.clearPreviews`). Params: {}. Menu: File.
- cmd_develop_set(): Set Develop Values (command `develop.set`). Params: {control?: controlId, value?: number, values?: {controlId: number}, ids?: [photo]} — see develop.controls; `
- cmd_develop_adjust(): Nudge Develop Value (command `develop.adjust`). Params: {control, delta}.
- cmd_develop_merge(): Apply Settings JSON (command `develop.merge`). Params: {settings: partial DevelopSettings JSON, label?}.
- cmd_develop_reset(): Reset Edits (command `develop.reset`). Params: {ids?}. Menu: Photo. Shortcut: Cmd+Shift+R.
- cmd_develop_updateProcess(): Update to Current Process (command `develop.updateProcess`). Params: {ids?}: moves the target photos (`ids`, else the selection) that are on an older rendering 
- cmd_develop_resetSection(): Reset Section (command `develop.resetSection`). Params: {section: light|curve|color|mixer|grading|effects|vignette|grain|detail|optics|geometry}.
- cmd_develop_resetControl(): Reset Control (command `develop.resetControl`). Params: {control}.
- cmd_develop_sectionEnabled(): Toggle Section (command `develop.sectionEnabled`). Params: {section: string, enabled: bool}.
- cmd_develop_autoBwMix(): Auto B&W Mix (command `develop.autoBwMix`). Params: {} — sets the black & white mix from the photo's colours (and switches to B&W).
- cmd_develop_auto(): Auto Settings (command `develop.auto`). Params: {}. Menu: Photo. Shortcut: Shift+A.
- cmd_develop_wb(): White Balance (command `develop.wb`). Params: {mode: asShot|auto|daylight|cloudy|shade|tungsten|fluorescent|flash|custom, temp?, tint?}.
- cmd_develop_wbPick(): White Balance Selector (command `develop.wbPick`). Params: {x, y} normalized image coords of a neutral point. Shortcut: W.
- cmd_develop_treatment(): Black & White (command `develop.treatment`). Params: {bw?: bool} (toggles when omitted). Menu: Photo. Shortcut: V.
- cmd_develop_profile(): Set Profile (command `develop.profile`). Params: {id: profile id (see profiles.list), amount?: 0..200}.
- cmd_profile_favorite(): Favorite Profile (command `profile.favorite`). Params: {id, favorite?: bool} (toggles when omitted).
- cmd_develop_curve(): Set Point Curve (command `develop.curve`). Params: {channel: master|red|green|blue, points: [[x,y],...] in 0..1}.
- cmd_crop_set(): Set Crop (command `crop.set`). Params: {rect?: [x0,y0,x1,y1] normalized in the straightened frame, angle?: degrees}.
- cmd_crop_drag(): Drag Crop Handle (command `crop.drag`). Params: {handle: topLeft|topRight|bottomRight|bottomLeft|top|right|bottom|left|move | 0..8, from: [x,y], to: [x,y] (norm
- cmd_crop_straighten(): Straighten (command `crop.straighten`). Params: {angle: degrees -45..45} — keeps the largest crop of the current aspect.
- cmd_crop_autoStraighten(): Auto Straighten (command `crop.autoStraighten`). Params: {} — level the horizon (or plumb lines) with the crop angle.
- cmd_crop_aspect(): Crop Aspect (command `crop.aspect`). Params: {aspect: "original"|"free"|"current" (lock the crop's present shape)|"toggle" (lock ↔ free)|"1x1"|"4x5"|"8.5x11"|"5
- cmd_crop_rotateAspect(): Rotate Crop Aspect (command `crop.rotateAspect`). Params: {}. Shortcut: X.
- cmd_crop_reset(): Reset Crop (command `crop.reset`). Params: {}. Shortcut: Cmd+Alt+R.
- cmd_develop_hdr(): HDR (command `develop.hdr`). Params: {enabled?: bool (default: toggle), maxEv?: number 0..5 (headroom limit, stops above SDR white)} — HDR editing: highlights a
- cmd_geometry_upright(): Upright (command `geometry.upright`). Params: {mode: off|auto|guided|level|vertical|full} — analyses the photo (line segments → vanishing points) and stores the
- cmd_geometry_guides(): Guided Upright Guides (command `geometry.guides`). Params: {guides: [[x0,y0,x1,y1], …] (≤ 4, normalized coords of the lens-corrected image), add?: bool (append 
- cmd_develop_copy(): Copy Edit Settings (command `develop.copy`). Params: {groups?: [settingsGroup]} (default: all but crop, masks, remove). Menu: Edit. Shortcut: Cmd+C.
- cmd_develop_pastePrevious(): Paste Settings from Previous (command `develop.pastePrevious`). Params: {ids?, groups?: [settingsGroup] (default: the copy groups)} — from the photo that was ac
- cmd_develop_paste(): Paste Edit Settings (command `develop.paste`). Params: {ids?, groups?: [settingsGroup] (paste only these of the copied groups)}. Menu: Edit. Shortcut: Cmd+V.
- cmd_develop_sync(): Sync Settings (command `develop.sync`). Params: {groups?} — copy the active photo's settings to all selected photos.
- cmd_develop_quickAdjust(): Quick Develop (command `develop.quickAdjust`). Params: {control: develop control id, delta, ids?} — add `delta` to the control on every target photo (each from 
- cmd_develop_matchExposure(): Match Total Exposures (command `develop.matchExposure`). Params: {ids?} — set each selected photo's Exposure so its total exposure (shutter × ISO ÷ aperture², p
- cmd_develop_autoSync(): Auto Sync (command `develop.autoSync`). Params: {on?: bool} (toggles when omitted) — edits to the active photo also change the other selected photos (only the s
- cmd_preset_apply(): Apply Preset (command `preset.apply`). Params: {id: presetId, amount?: 0..200 (percent), ids?}.
- cmd_preset_create(): Create Preset (command `preset.create`). Params: {name, group?, groups?: [settingsGroup]}. Menu: Photo.
- cmd_preset_delete(): Delete Preset (command `preset.delete`). Params: {id}.
- cmd_preset_favorite(): Favorite Preset (command `preset.favorite`). Params: {id, favorite?: bool}.
- cmd_preset_rename(): Rename Preset (command `preset.rename`). Params: {id, name}.

Find engine commands: `craft_mcp.py commands lightcraft --grep <word>` (ids + parameter docs).
