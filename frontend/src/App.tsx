import { Route, Routes } from "react-router-dom";

import AdminPanel from "./AdminPanel";
import BoardRoute from "./board/BoardRoute";
import ConfirmContact from "./ConfirmContact";
import ConfirmEmail from "./ConfirmEmail";
import ConsoleRoute from "./ConsoleRoute";
import FencerHome from "./FencerHome";
import FencerLayout from "./FencerLayout";
import FloorRoute from "./floor/FloorRoute";
import SheetPage from "./floor/sheet/SheetPage";
import NotFound from "./NotFound";
import PrivacyPage from "./PrivacyPage";
import ProfilePage from "./ProfilePage";
import RequireAuth from "./RequireAuth";
import ResetPassword from "./ResetPassword";
import TournamentDetail from "./TournamentDetail";
import TournamentPicker from "./TournamentPicker";
import VerifyScreen from "./VerifyScreen";

export default function App() {
  return (
    <Routes>
      {/* Public: the tournament list and a tournament's detail render for a
          visitor holding no credential (spec `public-browsing`). The one
          exception inside them is `/?tab=mine`, which names an account's own
          list — FencerLayout gates that tab itself, rather than `/` being
          split into two routes for what is otherwise the same screen. */}
      <Route element={<FencerLayout />}>
        <Route index element={<FencerHome />} />
        <Route path="t/:slug" element={<TournamentDetail />} />
        {/* the detail page on its Entrants tab: the same screen, addressed so
            that a roster can be linked to (spec public-entrants) */}
        <Route path="t/:slug/entrants" element={<TournamentDetail />} />
        <Route path="t/:slug/entrants/:discipline" element={<TournamentDetail />} />
        <Route path="t/:slug/entrants/events/:event" element={<TournamentDetail />} />
        <Route path="t/:slug/results" element={<TournamentDetail />} />
        <Route path="t/:slug/results/:discipline" element={<TournamentDetail />} />
        {/* a guest registration's management, its key in the fragment: the
            detail page on its registration tab (spec guest-registration) */}
        <Route path="t/:slug/manage" element={<TournamentDetail />} />
        {/* finishing a signup; public, since the account does not exist yet */}
        <Route path="verify" element={<VerifyScreen />} />
        {/* following a reset link; public, since the visitor cannot sign in */}
        <Route path="reset" element={<ResetPassword />} />
        {/* following an address-change link; public, since it may be opened
            on a device that is not signed in */}
        <Route path="confirm-email" element={<ConfirmEmail />} />
        {/* following a tournament's contact address link; public, since the
            mailbox may belong to no account */}
        <Route path="confirm-contact" element={<ConfirmContact />} />
        {/* what the code on a pool sheet opens; public, since whoever holds
            the paper sends its photo (spec floor-sheet-photo) */}
        <Route path="floor/sheet" element={<SheetPage />} />
        {/* the privacy notice: public, since it is owed before an account
            exists (spec privacy) */}
        <Route path="privacy" element={<PrivacyPage />} />
      </Route>
      {/* Everything else keeps the gate: Login renders in place at the
          requested URL, so the destination survives signing in. */}
      <Route element={<RequireAuth />}>
        <Route path="organizer" element={<TournamentPicker />} />
        <Route path="organizer/:slug/console" element={<ConsoleRoute />} />
        <Route path="organizer/:slug/console/:phase" element={<ConsoleRoute />} />
        <Route path="organizer/:slug/board" element={<BoardRoute />} />
        <Route path="organizer/:slug/board/:tab" element={<BoardRoute />} />
        <Route path="organizer/:slug/board/:tab/:discipline" element={<BoardRoute />} />
        <Route path="organizer/:slug/floor" element={<FloorRoute />} />
        <Route path="organizer/:slug/floor/:tab" element={<FloorRoute />} />
        <Route path="organizer/:slug/floor/:tab/:discipline" element={<FloorRoute />} />
        <Route path="admin" element={<AdminPanel />} />
        <Route path="profile" element={<ProfilePage />} />
      </Route>
      {/* Not-found is public: an address that names no screen is not a
          credential problem, and showing Login for one would tell a
          signed-out visitor to sign in for a page that does not exist. */}
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
