"""
Audit log repository for compliance and debugging.

Handles creation and retrieval of audit trail records.
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
import json

from app.core.logger import get_logger
from app.core.exceptions import DatabaseError
from app.database.repositories.base_repository import BaseRepository
from app.database.models.auth import AuditLog, User

logger = get_logger(__name__)


class AuditRepository(BaseRepository):
    """Repository for audit log management."""

    model = AuditLog

    def __init__(self, session: Session):
        """Initialize audit repository."""
        super().__init__(session)

    def create_log(
        self,
        user_id: Optional[UUID],
        action: str,
        entity_type: str,
        entity_id: Optional[UUID] = None,
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        changes: Optional[Dict[str, Any]] = None,
        ip_address: str = "",
        status: str = "success",
        error_message: Optional[str] = None
    ) -> AuditLog:
        """
        Create an audit log entry.
        
        Args:
            user_id: User performing the action
            action: Action name (e.g., 'create_sale')
            entity_type: Type of entity affected (e.g., 'Sale')
            entity_id: ID of affected entity
            old_values: Previous values (dict or JSON string)
            new_values: New values (dict or JSON string)
            changes: Changes made (dict or JSON string)
            ip_address: IP address of requester
            status: Operation status ('success' or 'failed')
            error_message: Error message if failed
            
        Returns:
            Created AuditLog instance
        """
        try:
            # Convert dicts to JSON strings if needed
            old_values_json = None
            if old_values:
                old_values_json = json.dumps(old_values) if isinstance(old_values, dict) else old_values
            
            new_values_json = None
            if new_values:
                new_values_json = json.dumps(new_values) if isinstance(new_values, dict) else new_values
            
            changes_json = None
            if changes:
                changes_json = json.dumps(changes) if isinstance(changes, dict) else changes
            
            log = AuditLog(
                user_id=user_id,
                action=action,
                entity_type=entity_type,
                entity_id=entity_id,
                old_values=old_values_json,
                new_values=new_values_json,
                changes=changes_json,
                ip_address=ip_address,
                timestamp=datetime.utcnow(),
                status=status,
                error_message=error_message
            )
            
            self.session.add(log)
            self.session.flush()
            
            logger.info(
                f"Audit: {action} on {entity_type} "
                f"(entity_id={entity_id}) by user {user_id} - {status}"
            )
            
            return log
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Failed to create audit log: {e}")
            raise DatabaseError(f"Failed to create audit log: {str(e)}")

    def get_user_actions(
        self,
        user_id: UUID,
        limit: int = 100,
        days: int = 30
    ) -> List[AuditLog]:
        """
        Get all actions performed by a user in recent period.
        
        Args:
            user_id: User ID
            limit: Maximum records to return
            days: Number of days to look back
            
        Returns:
            List of audit logs
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            return self.session.query(AuditLog).filter(
                AuditLog.user_id == user_id,
                AuditLog.timestamp >= cutoff_date,
                AuditLog.deleted_at.is_(None)
            ).order_by(AuditLog.timestamp.desc()).limit(limit).all()
            
        except Exception as e:
            logger.error(f"Failed to get user actions: {e}")
            raise DatabaseError(f"Failed to get audit logs: {str(e)}")

    def get_entity_history(
        self,
        entity_type: str,
        entity_id: UUID,
        limit: int = 50
    ) -> List[AuditLog]:
        """
        Get complete history for an entity.
        
        Args:
            entity_type: Type of entity
            entity_id: Entity ID
            limit: Maximum records to return
            
        Returns:
            List of audit logs for the entity
        """
        try:
            return self.session.query(AuditLog).filter(
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id,
                AuditLog.deleted_at.is_(None)
            ).order_by(AuditLog.timestamp.desc()).limit(limit).all()
            
        except Exception as e:
            logger.error(f"Failed to get entity history: {e}")
            raise DatabaseError(f"Failed to get audit logs: {str(e)}")

    def get_action_logs(
        self,
        action: str,
        limit: int = 100,
        days: int = 30,
        status: Optional[str] = None
    ) -> List[AuditLog]:
        """
        Get logs for specific action type.
        
        Args:
            action: Action name
            limit: Maximum records to return
            days: Number of days to look back
            status: Filter by status ('success' or 'failed')
            
        Returns:
            List of audit logs
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            query = self.session.query(AuditLog).filter(
                AuditLog.action == action,
                AuditLog.timestamp >= cutoff_date,
                AuditLog.deleted_at.is_(None)
            )
            
            if status:
                query = query.filter(AuditLog.status == status)
            
            return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()
            
        except Exception as e:
            logger.error(f"Failed to get action logs: {e}")
            raise DatabaseError(f"Failed to get audit logs: {str(e)}")

    def get_failed_actions(
        self,
        limit: int = 100,
        days: int = 7
    ) -> List[AuditLog]:
        """
        Get all failed actions in recent period.
        
        Args:
            limit: Maximum records to return
            days: Number of days to look back
            
        Returns:
            List of failed audit logs
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            return self.session.query(AuditLog).filter(
                AuditLog.status == "failed",
                AuditLog.timestamp >= cutoff_date,
                AuditLog.deleted_at.is_(None)
            ).order_by(AuditLog.timestamp.desc()).limit(limit).all()
            
        except Exception as e:
            logger.error(f"Failed to get failed actions: {e}")
            raise DatabaseError(f"Failed to get audit logs: {str(e)}")

    def get_sensitive_actions(
        self,
        limit: int = 100,
        days: int = 30
    ) -> List[AuditLog]:
        """
        Get sensitive actions (user management, settings, etc.).
        
        Args:
            limit: Maximum records to return
            days: Number of days to look back
            
        Returns:
            List of sensitive audit logs
        """
        try:
            sensitive_actions = [
                'create_user',
                'update_user',
                'delete_user',
                'update_setting',
                'close_business_day',
                'delete_product',
            ]
            
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            return self.session.query(AuditLog).filter(
                AuditLog.action.in_(sensitive_actions),
                AuditLog.timestamp >= cutoff_date,
                AuditLog.deleted_at.is_(None)
            ).order_by(AuditLog.timestamp.desc()).limit(limit).all()
            
        except Exception as e:
            logger.error(f"Failed to get sensitive actions: {e}")
            raise DatabaseError(f"Failed to get audit logs: {str(e)}")

    def get_audit_summary(self, days: int = 1) -> Dict[str, Any]:
        """
        Get summary statistics for audit logs.
        
        Args:
            days: Number of days to summarize
            
        Returns:
            Dictionary with summary statistics
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Total logs
            total_logs = self.session.query(AuditLog).filter(
                AuditLog.timestamp >= cutoff_date
            ).count()
            
            # Successful actions
            successful = self.session.query(AuditLog).filter(
                AuditLog.timestamp >= cutoff_date,
                AuditLog.status == "success"
            ).count()
            
            # Failed actions
            failed = self.session.query(AuditLog).filter(
                AuditLog.timestamp >= cutoff_date,
                AuditLog.status == "failed"
            ).count()
            
            # By action
            actions = self.session.query(
                AuditLog.action,
                func.count(AuditLog.id).label('count')
            ).filter(
                AuditLog.timestamp >= cutoff_date
            ).group_by(AuditLog.action).all()
            
            # By user
            users = self.session.query(
                AuditLog.user_id,
                func.count(AuditLog.id).label('count')
            ).filter(
                AuditLog.timestamp >= cutoff_date,
                AuditLog.user_id.isnot(None)
            ).group_by(AuditLog.user_id).all()
            
            return {
                'total_logs': total_logs,
                'successful': successful,
                'failed': failed,
                'by_action': {action: count for action, count in actions},
                'by_user': {str(user_id): count for user_id, count in users},
                'period_days': days,
            }
            
        except Exception as e:
            logger.error(f"Failed to get audit summary: {e}")
            raise DatabaseError(f"Failed to get summary: {str(e)}")

    def search_logs(
        self,
        action: Optional[str] = None,
        user_id: Optional[UUID] = None,
        entity_type: Optional[str] = None,
        status: Optional[str] = None,
        days: int = 30,
        limit: int = 100,
        offset: int = 0
    ) -> tuple[List[AuditLog], int]:
        """
        Search audit logs with multiple filters.
        
        Args:
            action: Filter by action
            user_id: Filter by user
            entity_type: Filter by entity type
            status: Filter by status
            days: Look back days
            limit: Page size
            offset: Page offset
            
        Returns:
            Tuple of (logs, total_count)
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            query = self.session.query(AuditLog).filter(
                AuditLog.timestamp >= cutoff_date,
                AuditLog.deleted_at.is_(None)
            )
            
            if action:
                query = query.filter(AuditLog.action == action)
            if user_id:
                query = query.filter(AuditLog.user_id == user_id)
            if entity_type:
                query = query.filter(AuditLog.entity_type == entity_type)
            if status:
                query = query.filter(AuditLog.status == status)
            
            # Get total count
            total_count = query.count()
            
            # Apply pagination
            logs = query.order_by(
                AuditLog.timestamp.desc()
            ).offset(offset).limit(limit).all()
            
            return logs, total_count
            
        except Exception as e:
            logger.error(f"Failed to search audit logs: {e}")
            raise DatabaseError(f"Failed to search logs: {str(e)}")


# Import func for SQL aggregation
from sqlalchemy import func
