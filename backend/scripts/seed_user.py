#!/usr/bin/env python3
"""Seed script to create initial admin user."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.core.database import async_session_maker
from app.core.security import get_password_hash
from app.models.organization import Organization
from app.models.user import User


async def seed_admin_user():
    """Create initial organization and admin user."""
    async with async_session_maker() as db:
        # Check if admin user already exists
        result = await db.execute(select(User).where(User.email == "admin@miner.io"))
        if result.scalar_one_or_none():
            print("Admin user already exists!")
            return

        # Check if org exists
        result = await db.execute(select(Organization).where(Organization.slug == "default"))
        org = result.scalar_one_or_none()

        if not org:
            # Create default organization
            org = Organization(
                name="Default Organization",
                slug="default",
                description="Default organization for admin",
            )
            db.add(org)
            await db.flush()
            print(f"Created organization: {org.name} (id: {org.id})")

        # Create admin user
        user = User(
            email="admin@miner.io",
            hashed_password=get_password_hash("admin123"),
            full_name="Admin User",
            org_id=org.id,
            roles=["owner", "admin"],
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        await db.commit()

        print(f"Created admin user:")
        print(f"  Email: admin@miner.io")
        print(f"  Password: admin123")
        print(f"  Organization: {org.name}")


if __name__ == "__main__":
    asyncio.run(seed_admin_user())
