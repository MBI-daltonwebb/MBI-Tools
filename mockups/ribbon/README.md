# Ribbon mockup

Two layout options as pyRevit tabs, for looking only. Every button just says which tool it
stands for; nothing touches a model. Icons: Tabler Icons (MIT), colored by group
(Deploy blue, Setup green, Review violet), with dark-theme versions.

- **Mockup A**: one tab, three panels (Deploy, Setup, Review); most-used tool large, the rest stacked.
  Chosen for the test period (D97) and built as the real `FirmToolsBeta.extension` tab (D99);
  remove this mockup's folder entry in pyRevit so its buttons don't sit next to the real ones.
- **Mockup B**: one panel, three drop-downs. The planned layout inside MBI Tools after testing (D97).

To see it: pyRevit tab > Settings > Custom Extension Directories > Add this `mockups\ribbon`
folder (not the repo root) > Save Settings and Reload. To remove it, delete that entry and reload.
Rebuild with `python mockups/build_mock.py <tabler outline svg folder> mockups/ribbon`.
