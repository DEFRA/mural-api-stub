#!/bin/bash

# Check for unpinned dependencies in pyproject.toml, Dockerfiles and Compose files.
# See the AICE Python, Docker and GitHub Actions style guides.
set -euo pipefail

errors=0

check_pyproject_toml() {
  local filename="$1"

  if [[ ! -f "$filename" ]]; then
    echo "ERROR: File not found: $filename"
    return 1
  fi

  local unpinned_deps=()
  local in_section=false
  local bracket_count=0

  while IFS= read -r line; do
    # Entering the project dependencies or the dev dependency group
    if [[ "$line" =~ ^(dependencies|dev)[[:space:]]*=[[:space:]]*\[ ]]; then
      in_section=true
      bracket_count=1
      continue
    fi

    if [[ "$in_section" == true ]]; then
      local opens="${line//[^\[]/}"
      local closes="${line//[^\]]/}"
      bracket_count=$((bracket_count + ${#opens} - ${#closes}))

      if [[ $bracket_count -le 0 ]]; then
        in_section=false
        continue
      fi

      if [[ "$line" =~ \"([^\"]+)\" ]]; then
        local dep="${BASH_REMATCH[1]}"
        if [[ ! "$dep" =~ == ]]; then
          unpinned_deps+=("$dep")
        fi
      fi
    fi
  done < "$filename"

  if [[ ${#unpinned_deps[@]} -gt 0 ]]; then
    echo "ERROR: Unpinned dependencies found in $filename:"
    printf '  %s\n' "${unpinned_deps[@]}"
    return 1
  fi
}

check_dockerfile() {
  local filename="$1"
  local stages=()
  local failed=0

  while IFS= read -r line; do
    # FROM [--platform=...] <image> [AS <name>]
    read -r -a parts <<< "$line"
    local image=""
    local stage=""
    local i
    for ((i = 1; i < ${#parts[@]}; i++)); do
      if [[ "${parts[$i]}" == --* ]]; then
        continue
      fi
      if [[ -z "$image" ]]; then
        image="${parts[$i]}"
      elif [[ "${parts[$i]}" =~ ^[Aa][Ss]$ ]] && ((i + 1 < ${#parts[@]})); then
        stage="${parts[$((i + 1))]}"
        break
      fi
    done

    if [[ "$image" == *'${'* || "$image" == *'$'* ]]; then
      echo "ERROR: $filename: image built from an ARG (Dependabot cannot see it): $line"
      failed=1
    elif [[ "$image" == "scratch" ]] || [[ " ${stages[*]-} " == *" $image "* ]]; then
      : # scratch or an earlier stage
    else
      local name="${image%%@*}"
      local tag=""
      if [[ "${name##*/}" == *:* ]]; then
        tag="${name##*:}"
      fi
      if [[ -z "$tag" || "$tag" == "latest" ]]; then
        echo "ERROR: $filename: base image has no exact tag: $line"
        failed=1
      fi
    fi

    if [[ -n "$stage" ]]; then
      stages+=("$stage")
    fi
  done < <(grep -iE '^[[:space:]]*FROM[[:space:]]' "$filename")

  return $failed
}

check_compose_file() {
  local filename="$1"
  local failed=0

  while IFS= read -r line; do
    if [[ ! "$line" =~ @sha256:[0-9a-f]{64} ]]; then
      echo "ERROR: $filename: image is not pinned to a digest: ${line#"${line%%[![:space:]]*}"}"
      failed=1
    elif [[ ! "$line" =~ image:[[:space:]]*[\"\']?[^@[:space:]]+:[^@/[:space:]]+@sha256: ]]; then
      echo "ERROR: $filename: image digest has no version tag (use image:tag@sha256:<digest>): ${line#"${line%%[![:space:]]*}"}"
      failed=1
    fi
  done < <(grep -E '^[[:space:]]*image:' "$filename")

  return $failed
}

check_pyproject_toml "pyproject.toml" || errors=1

while IFS= read -r -d '' file; do
  check_dockerfile "$file" || errors=1
done < <(find . -path ./.git -prune -o -path ./.venv -prune -o -path ./node_modules -prune -o \
  -type f \( -name 'Dockerfile' -o -name 'Dockerfile.*' -o -name '*.Dockerfile' \) -print0)

while IFS= read -r -d '' file; do
  check_compose_file "$file" || errors=1
done < <(find . -path ./.git -prune -o -path ./.venv -prune -o -path ./node_modules -prune -o \
  -type f \( -name 'compose*.yml' -o -name 'compose*.yaml' -o -name 'docker-compose*.yml' -o -name 'docker-compose*.yaml' \) -print0)

if [[ $errors -ne 0 ]]; then
  exit 1
fi

echo "All dependencies are properly pinned."
