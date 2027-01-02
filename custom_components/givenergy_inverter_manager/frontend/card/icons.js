// The tab icons, drawn in the colours of the picture: a soft filled shape with its outline in
// the text's colour, so each reads on a selected and an unselected tab in either theme.
const SUN = "#f5a623";
const BATTERY = "#1fbf9f";
const GRID = "#8b74e0";
const SKY = "#4a9fe0";

const fill = (d, colour) => `<path d="${d}" fill="${colour}" stroke="none"/>`;
const dot = (x, y, r, colour) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${colour}" stroke="none"/>`;
const line = (d, colour) => `<path d="${d}"${colour ? ` stroke="${colour}"` : ""}/>`;

const SHAPES = {
  // A socket, for the devices that plug into it.
  devices:
    fill("M6 5H26V27H6Z", `${SKY}55`) +
    line("M6 5H26V27H6Z") +
    dot(12, 16, 2, GRID) +
    dot(20, 16, 2, GRID),
  // A house with power running through it.
  "power-flow":
    fill("M6 14L16 6L26 14V27H6Z", `${SKY}55`) +
    line("M3.5 15L16 4.5L28.5 15M6.5 13V27.5H25.5V13") +
    fill("M17.5 12L11 20.5H15.5L14 26.5L21 17.5H16.5Z", SUN),
  // The sun over the day's hours.
  today:
    dot(16, 11, 5.5, SUN) +
    line("M16 1.8V3.4M7.2 11H8.8M23.2 11H24.8M9.6 4.6L10.8 5.8M22.4 4.6L21.2 5.8", SUN) +
    fill("M4 28V23H8V28ZM10.7 28V20H14.7V28Z", BATTERY) +
    fill("M17.3 28V21.5H21.3V28ZM24 28V25H28V28Z", GRID) +
    line("M2.5 28.5H29.5"),
  // The moon, and a battery filling under it.
  plan:
    fill("M13 3.5A9.5 9.5 0 1 0 22 16A8 8 0 0 1 13 3.5Z", `${GRID}88`) +
    line("M13 3.5A9.5 9.5 0 1 0 22 16A8 8 0 0 1 13 3.5Z") +
    fill("M21.5 20H27.5V28H21.5Z", BATTERY) +
    line("M20 15H29V29.5H20ZM22.5 15V12.5H26.5V15") +
    dot(25.5, 5.5, 1.4, SUN),
  // The sun coming up.
  tomorrow:
    fill("M8 23A8 8 0 0 1 24 23Z", SUN) +
    line("M16 3V11M12.5 6.5L16 3L19.5 6.5") +
    line("M4.5 15L7 17M27.5 15L25 17", SUN) +
    line("M2.5 23.5H29.5M7 28H25", SKY),
  // A bill with its total.
  bill:
    fill("M7 3H25V29L22 26.8L19 29L16 26.8L13 29L10 26.8L7 29Z", `${BATTERY}40`) +
    line("M7 3H25V29L22 26.8L19 29L16 26.8L13 29L10 26.8L7 29Z") +
    line("M11.5 9.5H20.5M11.5 14H20.5") +
    dot(16, 20, 3.6, SUN),
  settings:
    line("M4 9H28M4 16H28M4 23H28") + dot(21, 9, 3.6, SKY) + dot(11, 16, 3.6, BATTERY) + dot(19, 23, 3.6, SUN),
};

export const icon = (name) =>
  `<svg class="icon" viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${SHAPES[name] ?? ""}</svg>`;
