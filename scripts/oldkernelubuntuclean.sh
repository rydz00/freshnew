
#!/usr/bin/env bash

# Ubuntu Old Kernel Cleanup Utility
# Protects running and newest installed kernels.

set -euo pipefail

if [[ $(id -u) -ne 0 ]]; then
    echo "Please run as root: sudo $0"
    exit 1
fi

CURRENT_KERNEL=$(uname -r)
CURRENT_VERSION=${CURRENT_KERNEL%-*}

echo "======================================"
echo "       UBUNTU KERNEL CLEANUP"
echo "======================================"
echo "Currently running: $CURRENT_KERNEL"
echo

# Find installed kernel image packages
mapfile -t KERNELS < <(
    dpkg-query -W -f='${db:Status-Status} ${binary:Package}\n' 2>/dev/null |
    awk '$1=="installed" && $2 ~ /^linux-image-[0-9]/ {print $2}' |
    sort -V
)

if [[ ${#KERNELS[@]} -eq 0 ]]; then
    echo "No installed kernel packages found."
    exit 0
fi

# Determine newest kernel package
NEWEST="${KERNELS[-1]}"

echo "Installed kernels:"
echo "--------------------------------------"

CANDIDATES=()

for PKG in "${KERNELS[@]}"; do
    VERSION=${PKG#linux-image-}

    if [[ "$VERSION" == "$CURRENT_KERNEL" ]]; then
        echo "[PROTECTED - RUNNING] $PKG"
    elif [[ "$PKG" == "$NEWEST" ]]; then
        echo "[PROTECTED - NEWEST]  $PKG"
    else
        echo "[OLD]                  $PKG"
        CANDIDATES+=("$PKG")
    fi
done

echo
if [[ ${#CANDIDATES[@]} -eq 0 ]]; then
    echo "No removable old kernels identified."
    exit 0
fi

echo "======================================"
echo "Select kernels to uninstall"
echo "======================================"
echo "Enter kernel numbers separated by spaces."
echo "Enter A to select all old kernels."
echo "Enter Q to quit."
echo

for i in "${!CANDIDATES[@]}"; do
    echo "$((i+1))) ${CANDIDATES[$i]}"
done

echo
read -rp "Your selection: " SELECTION

if [[ "$SELECTION" =~ ^[Qq]$ ]]; then
    echo "Cancelled."
    exit 0
fi

SELECTED=()

if [[ "$SELECTION" =~ ^[Aa]$ ]]; then
    SELECTED=("${CANDIDATES[@]}")
else
    for NUM in $SELECTION; do
        if [[ ! "$NUM" =~ ^[0-9]+$ ]] ||
           (( NUM < 1 || NUM > ${#CANDIDATES[@]} )); then
            echo "Invalid selection: $NUM"
            exit 1
        fi
        SELECTED+=("${CANDIDATES[$((NUM-1))]}")
    done
fi

if [[ ${#SELECTED[@]} -eq 0 ]]; then
    echo "Nothing selected."
    exit 0
fi

echo
echo "Packages selected for removal:"
printf '  %s\n' "${SELECTED[@]}"

echo
read -rp "Are you sure? Type YES to continue: " CONFIRM

if [[ "$CONFIRM" != "YES" ]]; then
    echo "Cancelled."
    exit 0
fi

echo
echo "Removing selected kernels..."

apt-get purge -y "${SELECTED[@]}"

echo
read -rp "Run apt autoremove to clean unused dependencies? (y/n): " CLEAN

if [[ "$CLEAN" =~ ^[Yy]$ ]]; then
    apt-get autoremove --purge -y
fi

echo
echo "======================================"
echo "Kernel cleanup completed."
echo "======================================"
echo "Currently running kernel: $CURRENT_KERNEL"
echo "A reboot may be required to use a newer kernel."

