### Changed

- **Code that moves to another file is followed.** After a refactor, statements about code that only went to another file get its new place by themselves, instead of being listed as gone. A statement is still marked when it names the old file, when the code is in more than one place, or when fewer than five lines moved together.

### Fixed

- **The page test no longer says "light and dark look the same" on a computer with animations turned off.** It could read a color before the switch had shown.
