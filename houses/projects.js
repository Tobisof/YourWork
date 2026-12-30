// The House Projects catalogue. The first entry is shown first.
//
// This page is unlisted: nothing on the site links to it. Keep it free of names of people,
// companies, streets and towns, plot numbers and map images. The files are public.
//
// To add a project:
//   1. Copy the folder _template and name the copy after the project, e.g. garden-bench
//      (lowercase letters, digits and dashes).
//   2. Write the page in garden-bench/index.html and put its photos in the same folder.
//   3. Add an entry to the list below:
//
//   {
//     folder: "garden-bench",
//     title: "Garden Bench",
//     description: "One or two sentences about it.",
//     photo: "cover.jpg",  // optional: a photo from that folder, landscape 8:5 fits best
//     date: "May 2027",    // optional
//   },
const HOUSE_PROJECTS = [
  {
    folder: "barn-house",
    title: "Barn House",
    description: "A modern barn house with a glass gable, modelled in 3D. You can walk through it in the browser.",
    photo: "cover.webp",
    date: "December 2026",
  },
  {
    folder: "long-house",
    title: "Long House",
    description: "A long house with a timber front, a glass gable and a library on the gallery. You can walk through it in the browser.",
    photo: "cover.webp",
    date: "December 2026",
  },
];
