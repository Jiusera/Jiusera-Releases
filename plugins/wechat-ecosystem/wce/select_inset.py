"""Collapsed single-select chrome shared by the workbench and Studio."""

# Keep the native select (and its system picker). Two small currentColor strokes
# avoid an image request in the local settings page's hash-only CSP.
STYLE = """
.oa-management { --jiu-select-inset: 11px }
.oa-task-fields { --jiu-select-inset: 13px }
.oa-support-body, #wbMusicSongs { --jiu-select-inset: 9px }
#videoWorkspace, #sourceLibrary, #mediaMonitor, :host { --jiu-select-inset: 8px }
.oa-provider-grid [data-catalog], .cl-browse-revision { --jiu-select-inset: 6px }
.cl-look-select { --jiu-select-inset: 7px }
.cl-ruler-options { --jiu-select-inset: var(--cl-control-inset, 5px) }
@media (max-width:680px) {
  :host #project, :host #version, :host .toolbar-end select { --jiu-select-inset: 3px }
}
select:where(:not([multiple])):is(:not([size]), [size="0"], [size="1"]) {
  --jiu-select-pad: var(--jiu-select-inset, 12px);
  --jiu-select-arrow-end: calc(var(--jiu-select-pad) + var(--jiu-ink-offset, 0px));
  -webkit-appearance: none !important;
  appearance: none !important;
  padding-inline-start: var(--jiu-select-pad) !important;
  padding-inline-end: calc(var(--jiu-select-pad) + var(--jiu-select-reserve, 15px)) !important;
  text-overflow: ellipsis;
  background-image: linear-gradient(45deg, transparent 36%, currentColor 38% 62%, transparent 64%),
                    linear-gradient(-45deg, transparent 36%, currentColor 38% 62%, transparent 64%) !important;
  background-size: 5px 5px !important;
  background-repeat: no-repeat !important;
  background-origin: padding-box !important;
  background-position: right calc(var(--jiu-select-arrow-end) + 5px) center,
                       right var(--jiu-select-arrow-end) center !important;
}
select:dir(rtl):where(:not([multiple])):is(:not([size]), [size="0"], [size="1"]) {
  background-position: left var(--jiu-select-arrow-end) center, left calc(var(--jiu-select-arrow-end) + 5px) center !important;
}
/* Match the original intrinsic dimensions and align the Chinese glyph ink. */
#r10Box {
  --jiu-ink-offset: 1px;
  --jiu-select-reserve: 20px;
}
#r10Box select { line-height: 1.5 }
/* WebKit's macOS menulist previously supplied a more compact native bezel. */
@supports (-webkit-nbsp-mode: space) {
  #r10Box { --jiu-select-inset: 8px; --jiu-select-reserve: 15px }
  #r10Box select { padding-block: 0; min-block-size: 1.7143em }
}
@media (forced-colors: active) {
  select:where(:not([multiple])):is(:not([size]), [size="0"], [size="1"]) {
    forced-color-adjust: none;
    color: ButtonText !important;
    background-color: ButtonFace !important;
    border-color: ButtonText !important;
    box-shadow: none !important;
  }
  select:disabled:where(:not([multiple]):is(:not([size]), [size="0"], [size="1"])) { color: GrayText !important }
  select:focus-visible:where(:not([multiple]):is(:not([size]), [size="0"], [size="1"])) { outline: 2px solid Highlight; outline-offset: 1px }
  select option, select optgroup { forced-color-adjust: auto }
}
"""
