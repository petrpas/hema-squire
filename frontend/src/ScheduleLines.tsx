import DotJoined from "./DotJoined";

/** Optional when/where/remark line shared by discipline and action rows. The
 * caller decides how it's set off (the tournament face wraps it in a
 * `.detail-extra` line; the registration form's checklist already has its
 * own indented detail block, so it renders this plain). */
export default function ScheduleLines({
  when,
  where,
  remark,
}: {
  when?: string | null;
  where?: string | null;
  remark?: string | null;
}) {
  return <DotJoined parts={[when, where, remark]} />;
}
