"""Tests for kill_all_jobs functionality in JobManager."""

import asyncio
import pytest
from mcp_background_job.models import JobStatus
from mcp_background_job.service import JobManager


class TestKillAllJobs:
    """Test cases for kill_all_jobs functionality."""

    @pytest.mark.asyncio
    async def test_kill_all_jobs_no_jobs(self):
        """Test killing all jobs when there are no jobs."""
        manager = JobManager()
        killed_jobs = await manager.kill_all_jobs()
        assert len(killed_jobs) == 0

    @pytest.mark.asyncio
    async def test_kill_all_jobs_only_completed_jobs(self):
        """Test killing all jobs when there are only completed jobs."""
        manager = JobManager()

        # Start a job that completes quickly
        job_id = await manager.execute_command("echo 'quick'")
        await asyncio.sleep(0.5)  # Wait for completion

        # Ensure it is completed
        status = await manager.get_job_status(job_id)
        assert status == JobStatus.COMPLETED

        killed_jobs = await manager.kill_all_jobs()
        assert len(killed_jobs) == 0

    @pytest.mark.asyncio
    async def test_kill_all_jobs_running_jobs(self):
        """Test killing multiple running jobs."""
        manager = JobManager()

        # Start two long-running jobs
        job1 = await manager.execute_command("sleep 10")
        job2 = await manager.execute_command("sleep 10")

        # Ensure they are running
        assert await manager.get_job_status(job1) == JobStatus.RUNNING
        assert await manager.get_job_status(job2) == JobStatus.RUNNING

        killed_jobs = await manager.kill_all_jobs()

        # Verify both returned
        assert len(killed_jobs) == 2
        killed_ids = [job.job_id for job in killed_jobs]
        assert job1 in killed_ids
        assert job2 in killed_ids

        # Verify status is now KILLED
        assert await manager.get_job_status(job1) == JobStatus.KILLED
        assert await manager.get_job_status(job2) == JobStatus.KILLED

    @pytest.mark.asyncio
    async def test_kill_all_jobs_mixed_jobs(self):
        """Test killing jobs with a mix of running and completed jobs."""
        manager = JobManager()

        # Start a completed job
        completed_job = await manager.execute_command("echo 'done'")
        await asyncio.sleep(0.5)

        # Start a running job
        running_job = await manager.execute_command("sleep 10")

        killed_jobs = await manager.kill_all_jobs()

        # Verify only running job returned
        assert len(killed_jobs) == 1
        assert killed_jobs[0].job_id == running_job

        # Verify statuses
        assert await manager.get_job_status(running_job) == JobStatus.KILLED
        assert await manager.get_job_status(completed_job) == JobStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_kill_all_jobs_sorting(self):
        """Test that returned jobs are sorted by start time (newest first)."""
        manager = JobManager()

        # Start jobs with a slight delay to ensure different start times
        job1 = await manager.execute_command("sleep 10")
        await asyncio.sleep(0.1)
        job2 = await manager.execute_command("sleep 10")
        await asyncio.sleep(0.1)
        job3 = await manager.execute_command("sleep 10")

        killed_jobs = await manager.kill_all_jobs()

        assert len(killed_jobs) == 3
        # Should be job3, job2, job1 (newest first)
        assert killed_jobs[0].job_id == job3
        assert killed_jobs[1].job_id == job2
        assert killed_jobs[2].job_id == job1
