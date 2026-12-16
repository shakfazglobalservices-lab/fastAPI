"""
Database seeders for initial data population.

Populates predefined data like roles, permissions, and units.
"""

from sqlalchemy.orm import Session
from datetime import datetime

from app.core.logger import get_logger
from app.core.constants import (
    UserRole, Permission, ROLE_PERMISSIONS, PREDEFINED_UNITS, UnitType
)
from app.core.security import PasscodeValidator
from app.database.models.auth import Role, User, Permission as PermissionModel

logger = get_logger(__name__)


def seed_roles(session: Session) -> None:
    """
    Seed predefined roles.
    
    Args:
        session: Database session
    """
    logger.info("Seeding roles...")
    
    roles_data = [
        {
            "name": UserRole.OWNER,
            "description": "Owner/Administrator - Full system access"
        },
        {
            "name": UserRole.MANAGER,
            "description": "Manager - Operational management"
        },
        {
            "name": UserRole.SALESPERSON,
            "description": "Salesperson - Sales operations only"
        },
    ]
    
    for data in roles_data:
        # Check if role already exists
        existing = session.query(Role).filter(Role.name == data["name"]).first()
        if not existing:
            role = Role(**data)
            session.add(role)
            logger.info(f"Created role: {data['name']}")
    
    session.flush()


def seed_permissions(session: Session) -> None:
    """
    Seed all predefined permissions.
    
    Args:
        session: Database session
    """
    logger.info("Seeding permissions...")
    
    permissions_data = []
    for permission in Permission:
        permissions_data.append({
            "action": permission.value,
            "description": f"Permission: {permission.value}",
            "module": "default"
        })
    
    for data in permissions_data:
        # Check if permission already exists
        existing = session.query(PermissionModel).filter(
            PermissionModel.action == data["action"]
        ).first()
        if not existing:
            permission = PermissionModel(**data)
            session.add(permission)
            logger.info(f"Created permission: {data['action']}")
    
    session.flush()


def seed_role_permissions(session: Session) -> None:
    """
    Assign permissions to roles.
    
    Args:
        session: Database session
    """
    logger.info("Seeding role permissions...")
    
    for role_name, permission_actions in ROLE_PERMISSIONS.items():
        role = session.query(Role).filter(Role.name == role_name).first()
        if not role:
            logger.warning(f"Role {role_name} not found, skipping permissions")
            continue
        
        for permission_action in permission_actions:
            # Check if already assigned
            permission = session.query(PermissionModel).filter(
                PermissionModel.action == permission_action
            ).first()
            if not permission:
                logger.warning(f"Permission {permission_action} not found")
                continue
            
            # Check if already assigned
            from app.database.models.auth import RolePermission
            existing = session.query(RolePermission).filter(
                RolePermission.role_id == role.id,
                RolePermission.permission_id == permission.id
            ).first()
            
            if not existing:
                from app.database.models.auth import RolePermission
                rp = RolePermission(role_id=role.id, permission_id=permission.id)
                session.add(rp)
                logger.debug(f"Assigned {permission_action} to {role_name}")
    
    session.flush()
    logger.info("Role permissions seeded")


def seed_units(session: Session) -> None:
    """
    Seed default units of measurement.
    
    Args:
        session: Database session
    """
    from app.database.models.product import Unit
    
    logger.info("Seeding units...")
    
    units_data = [
        # Count units
        ("Pieces", "pcs", "count", "Individual pieces/items"),
        ("Dozen", "dz", "count", "12 pieces"),
        ("Box", "box", "count", "Box packaging"),
        ("Pack", "pk", "count", "Package"),
        
        # Weight units
        ("Kilogram", "kg", "weight", "1000 grams"),
        ("Gram", "g", "weight", "Base weight unit"),
        ("Milligram", "mg", "weight", "0.001 grams"),
        ("Metric Ton", "ton", "weight", "1000 kilograms"),
        ("Pound", "lb", "weight", "Imperial weight"),
        
        # Volume units
        ("Liter", "l", "volume", "1000 milliliters"),
        ("Milliliter", "ml", "volume", "0.001 liters"),
        ("Gallon", "gal", "volume", "Imperial volume"),
        ("Cubic Meter", "m³", "volume", "1000 liters"),
        
        # Length units
        ("Meter", "m", "length", "Base length unit"),
        ("Centimeter", "cm", "length", "0.01 meters"),
        ("Kilometer", "km", "length", "1000 meters"),
        ("Inch", "in", "length", "Imperial length"),
        ("Foot", "ft", "length", "Imperial length"),
        
        # Area units
        ("Square Meter", "m²", "area", "1 meter × 1 meter"),
        ("Square Kilometer", "km²", "area", "1000 × 1000 meters"),
        
        # Time units (for services, etc.)
        ("Hour", "hr", "time", "60 minutes"),
        ("Day", "day", "time", "24 hours"),
    ]
    
    for name, code, unit_type, description in units_data:
        # Check if exists
        existing = session.query(Unit).filter(Unit.code == code).first()
        if not existing:
            unit = Unit(name=name, code=code, unit_type=unit_type, description=description)
            session.add(unit)
            logger.debug(f"Created unit: {code}")
    
    session.flush()
    logger.info("Units seeded")


def seed_test_users(session: Session) -> None:
    """
    Seed test users for development.
    
    Uses bcrypt-hashed 6-character alphanumeric passcodes.
    
    Args:
        session: Database session
    """
    logger.info("Seeding test users...")
    
    test_users = [
        {
            "username": "admin",
            "passcode": "1A5G34",
            "first_name": "Admin",
            "last_name": "User",
            "email": "admin@jafash.local",
            "phone": "+234-800-0000-001",
            "role_name": UserRole.OWNER,
        },
        {
            "username": "manager",
            "passcode": "2B7K89",
            "first_name": "Manager",
            "last_name": "User",
            "email": "manager@jafash.local",
            "phone": "+234-800-0000-002",
            "role_name": UserRole.MANAGER,
        },
        {
            "username": "cashier",
            "passcode": "3C9M45",
            "first_name": "Cashier",
            "last_name": "User",
            "email": "cashier@jafash.local",
            "phone": "+234-800-0000-003",
            "role_name": UserRole.SALESPERSON,
        },
    ]
    
    for user_data in test_users:
        # Check if user already exists
        existing = session.query(User).filter(
            User.username == user_data["username"]
        ).first()
        if existing:
            logger.info(f"User {user_data['username']} already exists")
            continue
        
        # Get role
        role = session.query(Role).filter(
            Role.name == user_data["role_name"]
        ).first()
        if not role:
            logger.warning(f"Role {user_data['role_name']} not found")
            continue
        
        # Create user
        passcode = user_data.pop("passcode")
        role_name = user_data.pop("role_name")
        
        user = User(
            **user_data,
            role_id=role.id,
            passcode=PasscodeValidator.hash_passcode(passcode)
        )
        session.add(user)
        logger.info(f"Created test user: {user_data['username']} with passcode: {passcode}")
    
    session.flush()


def seed_initial_data(session: Session, include_test_data: bool = True) -> None:
    """
    Seed all initial database data.
    
    Args:
        session: Database session
        include_test_data: Whether to include test users
    """
    logger.info("=" * 60)
    logger.info("SEEDING INITIAL DATABASE DATA")
    logger.info("=" * 60)
    
    try:
        # Seed core data
        seed_roles(session)
        seed_permissions(session)
        seed_role_permissions(session)
        seed_units(session)
        
        # Seed test data if requested
        if include_test_data:
            seed_test_users(session)
        
        session.commit()
        logger.info("=" * 60)
        logger.info("DATABASE SEEDING COMPLETE")
        logger.info("=" * 60)
        
    except Exception as e:
        session.rollback()
        logger.error(f"Failed to seed database: {e}", exc_info=True)
        raise
