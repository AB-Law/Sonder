# Pictures in a note

Part of the [writing screen](README.md).

## The files

- [noteImage.ts](noteImage.ts) and [ImageView.tsx](ImageView.tsx): a picture and
  its description.
- [addImages.ts](addImages.ts) and [useImages.ts](useImages.ts): sending a
  picture, then putting it in the note.
- [ImageButton.tsx](ImageButton.tsx): choosing a file.
- [pictureInput.ts](pictureInput.ts): pasting and dropping.
- [ImageBanners.tsx](ImageBanners.tsx): "Adding picture…" and what went wrong.
- [imageApi.ts](imageApi.ts): the upload call and its limits.

## Rules that must stay true

1. A note holds a picture's ID, never a web address, so opening it loads nothing
   from another website.

## Decisions

- A picture goes in once the app has stored it. It is added by the Image button,
  by paste or by drop. Text that carries a drawing of itself is pasted as text.
- A new note is stored when its first picture is added.
- Enter on a chosen picture goes to its description, and Enter or Escape there
  goes back. Tab reaches it too.

## Tests

[images.test.tsx](images.test.tsx) and
[images.spec.ts](../../../e2e/images.spec.ts) cover adding, describing,
reloading and refused files.
