import type { ReactNode } from "react";
import { DataTable } from "./DataTable";

export type Column<T> = { key: string; header: ReactNode; align?: "left" | "right"; render: (row: T) => ReactNode; numeric?: boolean };

/** 兼容旧接口，统一走 DataTable（限高、吸顶表头、底部分页）。 */
export function Table<T>({ columns, rows, rowKey, rowClassName }: { columns: Column<T>[]; rows: T[]; rowKey: (row: T, i: number) => string; rowClassName?: (row: T) => string }) {
  return <DataTable columns={columns} rows={rows} rowKey={rowKey} rowClassName={rowClassName} />;
}
