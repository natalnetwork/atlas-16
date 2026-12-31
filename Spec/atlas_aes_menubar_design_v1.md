# AtlasAES MenuBar — design for a typed object tree

User direction: menu bar object table with menu entries, object entries,
separators and a system shutdown item. Shared ROM ownership, not duplicated
application menus. This is an approved architectural direction, not a
finished public ABI or active shutdown capability.

- MenuBar is a top-level typed resource belonging to the system or an
  authenticated active Window owner. Menus are titled groups, linked to
  their parent MenuBar. MenuItem has stable action ID, display text reference,
  enable/check properties and an optional keyboard accelerator.
- MenuObjectEntry is a typed reference to a permitted menu-safe visual
  resource (e.g. label, icon or toggle) with a defined selection behavior;
  reject unknown object type, stale owner/handle, cycles, out-of-bounds
  rectangles and invalid container relationships. Never interpret a guest
  pointer as an object. MenuSeparator occupies layout height but is not
  selectable and cannot carry an action or accelerator.
- Exactly one open menu/dropdown in the single-task profile; press/release
  and Escape/outside click cancellation must preserve the window's mode
  and ownership. No background scheduling. Reuse shared validator and
  rectangle/glyph/clip services; only dirty regions when retention proven.
- The system menu has a Shutdown entry distinct from Text mode. A user
  selection should invoke a native confirmation dialog. Dirty documents
  must offer a safe save/discard/cancel path, with errors preserving data.
  Stop admitting new operations, revoke app/guest access, drain outstanding
  verified writes, flush and verify the filesystem/driver, then ask the
  trusted HPS service for controlled termination. On failure report
  component, status and recovery, do not claim shutdown or simply blank
  the display. Until actual coordinated persistence and qualified HPS
  shutdown exists, the option must be disabled or explain unavailability.
  Never write unrestricted HPS commands via a guest menu action.

Next: native compact record schema, bounded resource validation and
selection lifecycle, fixed action ownership, non-selectable separator,
object-type and parent checks; integrate through Window/titlebar and
desktop menu before providing language bindings. Tests: stale/foreign
handle, disabled item, separator, duplicate action, modifier/key focus,
outside/Esc, malformed tree, safe confirmation and cancel. Later inject
write failure, dirty document, flush timeout, unavailable HPS and
success acknowledgement in isolated fixture; real board shutdown is
separate physical acceptance. No live device action performed.
