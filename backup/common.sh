# Shared by backup.sh and restore.sh.

files=/data/files

fail() {
    echo "$*" >&2
    exit 1
}

# query <database> <sql>: the answer alone, without headings.
query() {
    psql --dbname="$1" --no-psqlrc --set=ON_ERROR_STOP=1 -qAtc "$2"
}

# missing_images <list of owner/id> <folder>: listed images with no file.
missing_images() {
    LC_ALL=C comm -23 \
        <(LC_ALL=C sort "$1") \
        <(cd "$2" && find . -type f -printf '%P\n' | LC_ALL=C sort)
}
