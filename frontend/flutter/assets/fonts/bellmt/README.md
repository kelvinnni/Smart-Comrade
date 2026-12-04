# Bell MT heading face

Bell MT is the approved heading typeface for Smart Comrade. Its files ship with
Microsoft Office, not with Windows, and cannot be redistributed with this
application, so no `bellmt*.ttf` files are committed here.

## Current behaviour

`ScFonts.heading` is `'Bell MT'` with the fallback chain
`Times New Roman -> Georgia -> Liberation Serif -> DejaVu Serif -> serif`.
Times New Roman is bundled in `../times`, so headings render as a serif
everywhere — including Flutter web, which cannot use fonts installed on the
viewer's device.

## Enabling true Bell MT

1. Copy the licensed files into this folder:
   - `bellmt.ttf` (regular)
   - `bellmt_bold.ttf` (bold)
   - `bellmt_italic.ttf` (italic)
   - `bellmt_bold_italic.ttf` (bold italic)
2. Register them in `pubspec.yaml` under `flutter: fonts:`:

   ```yaml
   - family: Bell MT
     fonts:
       - asset: assets/fonts/bellmt/bellmt.ttf
       - asset: assets/fonts/bellmt/bellmt_italic.ttf
         style: italic
       - asset: assets/fonts/bellmt/bellmt_bold.ttf
         weight: 700
       - asset: assets/fonts/bellmt/bellmt_bold_italic.ttf
         style: italic
         weight: 700
   ```

3. Rebuild. No Dart change is needed: every heading already asks for
   `ScFonts.heading`.

Only do this if the Bell MT licence held by the project permits embedding the
font in the application.
