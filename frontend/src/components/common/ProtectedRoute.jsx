import {
  Navigate,
  useLocation,
} from "react-router-dom";

import {
  useAuth,
} from "../../context/AuthContext";


const ProtectedRoute = ({
  children,
  allowedUserType,
}) => {

  const {
    isAuthenticated,
    userType,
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

  if (
    allowedUserType &&
    userType !== allowedUserType
  ) {
    return (
      <Navigate
        to={allowedUserType === "admin" ? "/admin/login" : "/login"}
        replace
      />
    );
  }


  // ==================================================
  // AUTHENTICATED
  // ==================================================

  return children;
};


export default ProtectedRoute;