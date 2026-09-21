import {
  Navigate,
  useLocation,
} from "react-router-dom";

import {
  useAuth,
} from "../../context/AuthContext";


const ProtectedRoute = ({
  children,
}) => {

  const {
    isAuthenticated,
  } = useAuth();


  const location =
    useLocation();


  // ==================================================
  // NOT AUTHENTICATED
  // ==================================================

  if (!isAuthenticated) {

    return (
      <Navigate
        to="/login"
        replace
        state={{
          from:
            location.pathname,
        }}
      />
    );
  }


  // ==================================================
  // AUTHENTICATED
  // ==================================================

  return children;
};


export default ProtectedRoute;