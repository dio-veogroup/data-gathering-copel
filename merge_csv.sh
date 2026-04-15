#!/bin/bash

# Configuration
OUTPUT_FILE="merged_output.csv"

# Remove existing output file if it exists
[ -f "$OUTPUT_FILE" ] && rm "$OUTPUT_FILE"

# Find all matching files
FILES=(output_*.csv)

if [ "${#FILES[@]}" -gt 0 ] && [ -e "${FILES[0]}" ]; then
    # Grab the header from the first file and save it to the output
    head -n 1 "${FILES[0]}" > "$OUTPUT_FILE"

    # Append data without headers from all matching files
    for file in "${FILES[@]}"; do
        tail -n +2 "$file" >> "$OUTPUT_FILE"
    done

    echo "Successfully merged ${#FILES[@]} files into $OUTPUT_FILE"
else
    echo "No matching CSV files found."
fi
