"""
Database Migration Script
Fixes the filename display by updating all files to show encrypted filename
Run this once to fix existing database entries
"""

import os
import sys
from datetime import datetime
from werkzeug.utils import secure_filename

# Add the project directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db, EncryptedFile

def migrate_database():
    """Update all existing files to show encrypted filenames"""
    with app.app_context():
        try:
            # Get all files
            all_files = EncryptedFile.query.all()

            if not all_files:
                print("✓ No files to migrate")
                return

            print(f"Found {len(all_files)} file(s) to update...")
            updated_count = 0

            for file in all_files:
                # Check if filename needs updating (if it's not showing .enc extension)
                if not file.filename.endswith('.enc'):
                    # Generate proper encrypted filename from original filename
                    timestamp = file.created_at.strftime('%Y%m%d_%H%M%S')
                    secure_name = secure_filename(file.original_filename)
                    new_encrypted_filename = f"{timestamp}_{secure_name}.enc"

                    old_filename = file.filename
                    file.filename = new_encrypted_filename

                    print(f"  Updated: {old_filename}")
                    print(f"       → {new_encrypted_filename}")
                    updated_count += 1
                else:
                    print(f"  Skipped: {file.filename} (already encrypted)")

            # Commit all changes
            if updated_count > 0:
                db.session.commit()
                print(f"\n✓ Successfully updated {updated_count} file(s)")
            else:
                print(f"\n✓ All {len(all_files)} file(s) are already properly formatted")

        except Exception as e:
            print(f"✗ Error during migration: {str(e)}")
            db.session.rollback()
            return False

    return True

if __name__ == '__main__':
    print("======================================")
    print("  Database Migration Script")
    print("======================================\n")

    if migrate_database():
        print("\n✓ Migration completed successfully!")
        print("Restart your Flask server and refresh the browser.")
    else:
        print("\n✗ Migration failed!")
