#!/usr/bin/env bash

# Copyright 2026 Terradue
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

set -euo pipefail
base=${1:-http://127.0.0.1:8091}
base=${base%/}
for path in / /conformance /collections /collections/observations /collections/observations/items /collections/observations/items/rome; do
  curl --fail-with-body --silent --show-error "$base$path"
  printf '\n'
done
curl --fail-with-body --silent --show-error --get "$base/collections/observations/items" \
  --data-urlencode 'bbox=10,40,15,45' --data-urlencode 'limit=1'
printf '\n'
