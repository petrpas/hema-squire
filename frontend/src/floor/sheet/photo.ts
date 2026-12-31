/** The long edge past which the model scales a picture down itself. */
export const MAX_EDGE = 2576;

/** The size a photo is sent at: as it is, or scaled to `MAX_EDGE`. */
export function sentSize(width: number, height: number): [number, number] {
  const scale = Math.min(1, MAX_EDGE / Math.max(width, height));
  return [Math.round(width * scale), Math.round(height * scale)];
}

/** The photo as it is sent: upright, scaled, a JPEG without the camera's data
 *  (design read-sheet-photo D3). A phone's photo is several times larger than
 *  what is read from it, and a hall's signal is weak. Null where the browser
 *  cannot open the file as a picture. */
export async function prepared(file: Blob): Promise<Blob | null> {
  let picture: ImageBitmap;
  try {
    // turned as the camera held it says
    picture = await createImageBitmap(file, { imageOrientation: "from-image" });
  } catch {
    return null;
  }
  const canvas = document.createElement("canvas");
  [canvas.width, canvas.height] = sentSize(picture.width, picture.height);
  canvas.getContext("2d")?.drawImage(picture, 0, 0, canvas.width, canvas.height);
  picture.close();
  return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.88));
}
