#!/bin/bash
set -euo pipefail

SRC_LIST="/home/ec2-user/openshell-lab-kit/rsync/rsync-list.txt"
DST="/home/ec2-user/openshell-lab-kit/sandbox-mount"

while IFS= read -r src; do
    [[ -z "$src" || "$src" == \#* ]] && continue

    rsync -aR \
        --chown=ec2-user:ec2-user \
        --chmod=D755,F644 \
        "$src" \
        "$DST/"
done < "$SRC_LIST"