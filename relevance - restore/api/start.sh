#!/bin/bash

# Define the location of the lock file
LOCKFILE="/tmp/receiver_relevance.lock"

# Check if the lock file exists
if [ -e "$LOCKFILE" ]; then
    echo "Script is already running."
    exit 1 # Exit if lock file is found
fi

# Create the lock file and ensure it gets removed when the script exits
# The 'trap' command cleans up the lock file even if the script is interrupted
trap "rm -f $LOCKFILE" EXIT

# Create the lock file itself (by redirecting output to it)
touch "$LOCKFILE"

# Run the actual command
echo "Starting python script..."
time python3 /opt/api/subscriber/receiver.relevance_score.py
echo "Script finished."

# The trap command will automatically remove the lock file upon exit
