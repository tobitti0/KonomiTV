from tortoise import BaseDBAsyncClient


async def upgrade(db: BaseDBAsyncClient) -> str:
    # 旧フォークでは本流の 12・13 と同じ番号で CM 解析を段階的に導入した。
    # 既にある列・解析履歴はそのまま残し、本流からの移行時や新規インストール時だけ不足する列を作る。
    columns = {column['name'] for column in await db.execute_query_dict('PRAGMA table_info("recorded_videos")')}
    statements: list[str] = []
    if 'cm_analysis_status' not in columns:
        statements.append("""
            ALTER TABLE "recorded_videos" ADD COLUMN "cm_analysis_status" VARCHAR(255) NOT NULL DEFAULT 'Unanalyzed';
            UPDATE "recorded_videos" SET "cm_analysis_status" = 'Completed' WHERE "cm_sections" IS NOT NULL;
        """)

    for column_name, column_type in (
        ('cm_analysis_error', 'JSON'),
        ('cm_analysis_started_at', 'TIMESTAMP'),
        ('cm_analysis_completed_at', 'TIMESTAMP'),
        ('cm_analysis_elapsed_time', 'REAL'),
    ):
        if column_name not in columns:
            statements.append(f'ALTER TABLE "recorded_videos" ADD COLUMN "{column_name}" {column_type};')

    # 旧フォークと同じテーブル・索引を作る。旧番号の履歴だけを消して、新番号は Aerich に記録させる。
    statements.append("""
        CREATE TABLE IF NOT EXISTS "cm_analysis_runs" (
            "id" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
            "recorded_video_id" INT NOT NULL REFERENCES "recorded_videos" ("id") ON DELETE CASCADE,
            "status" VARCHAR(255) NOT NULL,
            "trigger" VARCHAR(255) NOT NULL,
            "cm_sections" JSON,
            "stage_results" JSON NOT NULL DEFAULT '[]',
            "error" JSON,
            "started_at" TIMESTAMP NOT NULL,
            "completed_at" TIMESTAMP,
            "elapsed_time" REAL,
            "created_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
            "updated_at" TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS "idx_cm_analysis_runs_recorded_video_created_at"
            ON "cm_analysis_runs" ("recorded_video_id", "created_at");
        CREATE INDEX IF NOT EXISTS "idx_cm_analysis_runs_status" ON "cm_analysis_runs" ("status");
        DELETE FROM "aerich" WHERE "app" = 'models'
            AND "version" IN ('12_20260727010000_update.py', '13_20260808010000_update.py');
    """)
    return '\n'.join(statements)


async def downgrade(db: BaseDBAsyncClient) -> str:
    return """
        DROP TABLE "cm_analysis_runs";
        ALTER TABLE "recorded_videos" DROP COLUMN "cm_analysis_elapsed_time";
        ALTER TABLE "recorded_videos" DROP COLUMN "cm_analysis_completed_at";
        ALTER TABLE "recorded_videos" DROP COLUMN "cm_analysis_started_at";
        ALTER TABLE "recorded_videos" DROP COLUMN "cm_analysis_error";
        ALTER TABLE "recorded_videos" DROP COLUMN "cm_analysis_status";
    """


MODELS_STATE = (
    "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"
    "U1m44ZKkfv9By2MMFVSYzW9mL/8HE0Dl6A=="
)
