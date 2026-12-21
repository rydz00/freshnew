#!/usr/bin/env bash

echo "======================================"
echo "         ROKU VIDEO CONVERTER"
echo "======================================"
echo
echo "1. Convert a single video file"
echo "2. Enter multiple video filenames"
echo

read -r -p "Select option (1 or 2): " OPTION

FILES=()

case "$OPTION" in

    1)
        echo
        read -e -r -p "Enter video filename: " filename
	filename=$(printf '%s' "$filename" | sed -E 's/\\(.)/\1/g')
        [[ -n "$filename" ]] && FILES+=("$filename")
        ;;

    2)
        echo
        echo "Enter filenames, one per line."
        echo "TAB = filename completion"
        echo "Ctrl+D = finish input"
        echo

        while read -e -r -p "File: " filename; do
            [[ -z "$filename" ]] && continue
            [[ "$filename" == \#* ]] && continue
            FILES+=("$filename")
        done
        ;;

    *)
        echo "Invalid selection."
        exit 1
        ;;
esac

if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "ERROR: ffmpeg is not installed."
    exit 1
fi

SUCCESS=0
FAILED=0
SKIPPED=0

echo
echo "Files to process: ${#FILES[@]}"

for inputfile in "${FILES[@]}"; do

    if [[ ! -f "$inputfile" ]]; then
        echo "NOT FOUND: $inputfile"
        ((FAILED++))
        continue
    fi

    outputfile="${inputfile%.*}.roku.mp4"

    if [[ -f "$outputfile" ]]; then
        echo "SKIPPING: $outputfile already exists"
        ((SKIPPED++))
        continue
    fi

    echo
    echo "======================================"
    echo "Converting: $inputfile"
    echo "Output:     $outputfile"
    echo "======================================"

    if ffmpeg -hide_banner -i "$inputfile" \
        -c:v copy \
        -c:a aac \
        -b:a 192k \
        -ac 2 \
        -ar 48000 \
        "$outputfile"; then

        echo "SUCCESS"
        ((SUCCESS++))
    else
        echo "FAILED"
        rm -f "$outputfile"
        ((FAILED++))
    fi

done

echo
echo "======================================"
echo "         CONVERSION SUMMARY"
echo "======================================"
echo "Successful: $SUCCESS"
echo "Failed:     $FAILED"
echo "Skipped:    $SKIPPED"
echo "======================================"

