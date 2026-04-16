import { Server, Filter } from 'lucide-react';
import type { ResultData } from '../types';
import { Skeleton } from '@/components/ui/skeleton';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

interface Props {
  data: ResultData | null;
  isLoading?: boolean;
}

export const ResultsTable: React.FC<Props> = ({ data, isLoading }) => {
  if (isLoading) {
    return (
      <div className="p-4 space-y-4 w-full h-full">
        <div className="flex gap-2 mb-6">
          <Skeleton className="h-6 w-24" />
          <Skeleton className="h-6 w-24" />
          <Skeleton className="h-6 w-24" />
        </div>
        {[...Array(6)].map((_, i) => (
          <Skeleton key={i} className="h-10 w-full" />
        ))}
      </div>
    );
  }

  if (!data || data.columns.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center p-12 text-muted-foreground h-full border border-dashed rounded-lg m-4">
        <Filter className="w-8 h-8 mb-3 opacity-20" />
        <p className="text-sm">Submit a query to view results</p>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full w-full">
      <div className="px-4 py-2 flex items-center justify-between border-b bg-muted/10 shrink-0">
        <div className="flex items-center gap-2">
           <Server className="w-4 h-4 text-emerald-500" />
           <span className="text-xs font-medium text-muted-foreground tracking-wide uppercase">Dataset</span>
        </div>
        <span className="text-[10px] font-mono text-muted-foreground bg-muted px-2 py-0.5 rounded border">
          {data.row_count} {data.row_count === 1 ? 'row' : 'rows'}
        </span>
      </div>
      
      <div className="flex-1 min-h-0 overflow-auto custom-scrollbar">
        <Table>
          <TableHeader className="bg-background sticky top-0 z-10 shadow-sm border-b">
            <TableRow className="hover:bg-transparent border-none">
              {data.columns.map((col, idx) => (
                <TableHead key={idx} className="h-9 px-4 text-xs font-medium text-muted-foreground">
                  {col}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.rows.length === 0 ? (
              <TableRow>
                <TableCell colSpan={data.columns.length} className="text-center py-8 text-sm text-muted-foreground">
                  No data returned for this query.
                </TableCell>
              </TableRow>
            ) : (
              data.rows.map((row, rowIdx) => (
                <TableRow key={rowIdx} className="hover:bg-muted/50 transition-colors border-b-border/50">
                  {row.map((cell, cellIdx) => (
                    <TableCell key={cellIdx} className="px-4 py-2.5 text-sm font-medium text-foreground">
                      {cell === null ? (
                        <span className="text-muted-foreground/50 italic text-xs">NULL</span>
                      ) : typeof cell === 'number' ? (
                        <span className="font-mono text-emerald-400/90">{cell}</span>
                      ) : (
                        cell.toString()
                      )}
                    </TableCell>
                  ))}
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  );
};
