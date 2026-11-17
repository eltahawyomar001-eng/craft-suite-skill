# concat: MCP tools (v0.2.9)

Generated 2026-11-07 from the installed Concat. Regenerate: `scripts/gen_reference.sh`. Tested usage and gotchas: `reference/concat.md`.

- concat_version(): What this Concat speaks: the API version, the build, its capabilities, and how this MCP server reaches it (`mcp.mode`: "window" when it goes through the open Co
- project_list(): The projects this machine opened most recently, newest first: each one's folder `path`, name, frame size and rate. A project is a folder; every other project to
- project_create(location, name, video): Creates a project folder named `name` inside the existing directory `location`, and opens it. `video` sets the frame and rate (1920×1080 at 30 fps when absent).
- project_open(path): Opens a project folder so it can be read and edited. Opening one already open returns it as it stands, unsaved edits included. Refused when the Concat window ha
- project_save(name, path): Writes an open project's document to its folder; edits are only in memory until this is called. `name` renames the project as it saves.
- project_close(path, save): Closes an open project. With `save: true` it is saved first; otherwise unsaved edits are dropped.
- timeline_read(path): An open project's active timeline as a compact summary: frame size and fps, the lanes (`tracks`, top to bottom, with their ids), every clip in time order with i
- project_get(path): An open project's full state: every timeline, clip field, media item and setting, as the editor holds it. Large; `timeline_read` is usually enough.
- project_set_video(path, video): Sets the active timeline's frame (width, height in pixels) and rate (rateNum/rateDen frames a second, e.g. 30000/1001 for 29.97) as one undoable edit.
- media_probe(path): Reports what is inside a video, audio or image file - duration in seconds, streams, frame size and rate, codecs - without changing any project.
- media_import(file, path): Adds a file (an absolute path) to an open project's media bin, as dropping it on the window does. The new item's id is the summary's `createdId`; place it on th
- edit_apply(command, path): Applies any one edit command to an open project, as one undoable step. `command` is an object tagged by `op` - every edit the window can make is one, with the s
- edit_undo(path): Steps an open project's history back one edit (a batch is one edit).
- edit_redo(path): Steps an open project's history forward one edit.
- clip_add(mediaId, path, ripple, start, trackId): Places a clip of a media item (`mediaId`, from the bin) on a lane (`trackId`, from `timeline_read`) starting at `start` seconds. Its length is the media's (5 s 
- clips_add_sequence(mediaIds, path, ripple, start, trackId): Lays several media items (`mediaIds`, from the bin, in order) end to end starting at `start` seconds, each its media's length (5 s for a still), in one undoable
- clip_trim(clipId, delta, edge, path, ripple): Moves one edge of a clip by `delta` seconds of timeline: `edge` "start" with a positive delta shortens it from the head (the picture does not slide), "end" with
- clips_split(clipIds, path, time): Cuts each named clip in two at `time` seconds on the timeline. The first part keeps the id; the second gets a new one. Clips the time does not fall inside are l
- clips_move(moves, path): Moves clips in one undoable step: each to a new `start` (seconds, at least 0) and `trackId`. Unknown ids are skipped.
- clips_remove(clipIds, path, ripple): Deletes clips from the active timeline. `ripple: true` closes the gaps they leave on their lanes, and on the main lane the other lanes follow while the timeline
- clip_update(clipId, patch, path): Changes only the fields given in `patch`: volume (gain, 1 is unchanged, may exceed 1), fadeIn/fadeOut (seconds), opacity (0-1), muted, flipH/flipV, blend, crop 
- clip_mask(clipId, mask, path): Keeps part of a clip's picture with a shape, or with `mask: null` takes the mask off. `shape` is linear, mirror, circle, rectangle, heart or star; `x`/`y` move 
- clip_stabilize(clipId, path, stabilize): Takes the camera's shake out of a video clip, or with `stabilize: null` stops. `smoothness` 0-1 (low keeps pans and removes jitter, high leaves only the slowest
- clip_frame(at, clipId, framing, path): Sizes a picture to the frame in one step: `framing` "fit" shows all of it (bars where the shapes differ), "fill" covers the frame and crops the overhang. Where 
- timeline_background(background, path, timelineId): Sets what shows behind pictures that do not cover the frame, on a whole timeline (`timelineId` from `timeline_read`): `{"kind": "none"}` (black), `{"kind": "blu
- timeline_linkage(on, path, timelineId): Turns linkage on or off for a timeline (`timelineId` from `timeline_read`, `on`). On - the default - a ripple on the main lane (the lowest one with a picture) m
- clip_transform(clipId, offsetX, offsetY, path, rotation, scale, stretchX, stretchY): Sets a picture's placement; only the fields given change. scale 0.05-8 (1 fits the frame), offsetX/offsetY as fractions of the frame's width/height from the cen
- clip_speed(clipId, path, ripple, speed): Plays a clip faster or slower: `speed` from 0.0625 to 16 (2 is double speed). The same stretch of source is kept, so the clip's length on the timeline changes.
- title_add(above, duration, offsetY, path, start, style, trackId): Places a title (text over the picture) at `start` seconds for `duration` seconds (4 s when absent). `style` sets the words and look - `content`, `fontFamily`, `
- title_style_words(clipId, end, patch, path, start): Gives some of a title's words a look of their own, as dragging over them in the window's Text tab does: the characters `start` to `end` (counted in characters o
- title_clear_word_styles(clipId, end, path, start): Gives a title's words back to its own look: every look of their own between the characters `start` and `end`, or on all of its words when they are left out.
- captions_add(captions, offsetY, path, style): Places a run of captions in one undoable step: one title per entry, from `start` to `end` seconds, each on a lane above the picture. `style` applies to all of t
- keyframe_set(at, clipId, ease, path, property, value): Animates a clip: puts a key on `property` (scale, offsetX, offsetY, rotation, opacity, volume, or a mask's maskX, maskY, maskWidth, maskHeight, maskRotation, ma
- keyframe_clear(at, clipId, path, property): Removes the key on `property` at `at` (a fraction of the clip's length), if there is one.
- effect_layer_add(duration, effectId, name, path, sound, start, trackId): Places an effect or look as a layer over the timeline: from `start` for `duration` seconds (5 s when absent), it treats everything beneath it. `effectId` is a p
- effect_key_set(at, clipId, ease, entry, key, path, value): Puts a key on one parameter (`key`, from `effects_list`) of one effect in a clip's chain (`entry`, its index in the clip's videoEffects, from 0) at `at` (a frac
- track_add(bottom, path): Adds a lane to the active timeline: on top, or with `bottom: true` under every other. Its id is `createdId`.
- effects_list(kind): Every effect package this build has - id, name, kind ("effect", "filter", "audio", "transition" or "generator"), category and each parameter's key, range, defau
- template_list(): The template library: each template's folder, name and the slots (placeholder media ids) a project made from it must fill.
- template_instantiate(fills, location, name, template): Makes a project from a template - `template` (its folder), `location` and `name` as for `project_create` - with every slot filled by a file (`fills`: [{mediaId,
- export_start(codec, colorRange, crf, hdr, height, output, path, preset, rateDen, rateNum, tenBit, width): Starts rendering an open project's active timeline to `output` (an .mp4 path), as the window's Export does. Returns at once with a `job` id; follow it with `exp
- export_status(job): How an export job stands, at once: `state` ("running", "done", "cancelled" or "failed"), `stage` ("cutout", "stabilize", "rendering", "mixing audio" or "muxing"
- export_wait(job, timeoutSeconds): Waits for an export job to end, up to `timeoutSeconds` (60 by default, 600 at most), reporting progress as it goes, and returns its status as `export_status` do
- export_cancel(job): Stops a running export job at its next frame; it then ends as "cancelled".
- preview_frame(height, output, path, time, width): Renders the true composited frame at `time` seconds on an open project's timeline and returns it as an image to look at - titles, effects and transforms include

Edit ops for `edit_apply` (`command.op`): see the tool's input schema (`craft_mcp.py` can dump it) or reference/concat.md.
