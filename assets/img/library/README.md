# Brand image library

Source renders, alternate crops and WebP conversions. Most of these files are an
archive that no page uses. A few are live: eight when this was written on
January 1, 2027.

`scripts/build-release.py` publishes a library image only when a published page,
stylesheet, script or data file names it. To use one, link to it. To stop
publishing one, remove the last link to it. Nothing needs moving.

The build fails if a page names a library image that isn't here, or if an image
no page names gets into the release.

Before deleting a file, check that no page names it and that no other site links
to it by its full address.
