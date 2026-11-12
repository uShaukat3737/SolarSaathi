SPLIT_PRIORITY = ("test", "val", "train")


def find_cross_split_duplicates(
    hashes_by_split: dict[str, dict[str, int]], *, max_distance: int, within_split: bool = False
) -> set[str]:
    """Mark duplicates in lower-priority splits using Hamming distance."""
    retained_hashes: set[int] = set()
    duplicates: set[str] = set()
    for split in SPLIT_PRIORITY:
        split_hashes = hashes_by_split.get(split, {})
        retained_in_split = retained_hashes if within_split else set()
        for path, image_hash in split_hashes.items():
            if any((image_hash ^ other).bit_count() <= max_distance for other in retained_hashes):
                duplicates.add(path)
            else:
                retained_in_split.add(image_hash)
        retained_hashes.update(retained_in_split)
    return duplicates
